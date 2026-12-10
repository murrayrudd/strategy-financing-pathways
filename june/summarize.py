"""Summarize every matched path; verify the control against the released endpoint records."""
from argparse import ArgumentParser
from collections import Counter
import csv
import json
from pathlib import Path


def write_csv(p,rows):
    with p.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def first_failure(row):
    fail=row['debt_shortfall'] or row['operating_shortfall'] or {}
    return fail.get('date',''),fail.get('kind','operating_payment' if fail else ''),fail.get('security',''),fail.get('amount_usd','')


def main():
    parser=ArgumentParser()
    parser.add_argument('--records',type=Path,required=True)
    parser.add_argument('--release',type=Path,required=True,help='Materialized v2.0.0 model directory')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for p in sorted(args.records.glob('*.json')):
        rows.extend(json.loads(p.read_text())['rows'])
    ids={c['id'] for c in json.loads((args.release/'data/rdm_main.json').read_text())[::16]}
    assert len(rows)==2000 and len(ids)==125
    index={(r['id'],r['policy'],r['horizon'],r['authority'],r['forecast']):r for r in rows}
    assert len(index)==len(rows)
    reference=0
    with (args.release/'results/rdm/main.jsonl').open() as f:
        for line in f:
            case=json.loads(line)
            if case['id'] not in ids:continue
            for a in case['rows']:
                if a['policy'] not in ('common_12m','retire_12m') or a['structure']!='continuation':continue
                r=index[case['id'],a['policy'],a['horizon'],'pooled','informed']
                for k in a:
                    assert r[k]==a[k], (case['id'],k,r[k],a[k])
                reference+=1
    assert reference==500
    matches=0
    for r in rows:
        if r['forecast']=='fixed50' and r['realized_put_fraction']==.5:
            a=index[r['id'],r['policy'],r['horizon'],r['authority'],'informed']
            assert {k:v for k,v in r.items() if k!='forecast'}=={k:v for k,v in a.items() if k!='forecast'}
            matches+=1
    opening=846000/371603000
    outcomes=['cash_service','preferred_continuity','common_preservation','joint_success','bitcoin_growth']
    flats=[]
    for r in rows:
        board=r['board']
        r['bitcoin_growth']=bool(r['cash_service'] and r['Bitcoin_per_economic_share']>opening)
        diag={k:(board[k] if board else '') for k in ('reserve','floor','unrestricted_cash','first_floor_gap','floor_gap_days','max_floor_gap','reserve_build_gross','reserve_drawn','direct_paid')}
        diag.update({f'net_btc_sales_{k}':(board['net_sales_by_purpose'][k] if board else '') for k in ('build','replenish','direct')})
        fd,fk,fs,fa=first_failure(r)
        flats.append({**{k:r[k] for k in ('id','policy','authority','forecast','realized_put_fraction','horizon','path_sha256',*outcomes,'common_backing_per_share','Bitcoin_per_economic_share','cash_usd','last_date')},
                      'first_cash_failure_date':fd,'first_cash_failure_kind':fk,'security':fs,'shortfall_usd':fa,
                      'first_preferred_omission_date':(r['first_preferred_miss'] or {}).get('date',''),
                      'first_preferred_omission_security':(r['first_preferred_miss'] or {}).get('security',''),**diag})
    write_csv(args.out/'endpoints.csv',flats)
    cells=[('pooled','informed'),('pooled','fixed50'),('june','informed'),('june','fixed50')]
    contrasts=[(0,1),(0,2),(0,3),(1,3),(2,3)]
    counts=[];pairs=[];transitions=[];missed=[]
    for horizon in ('2031-06-30','2033-06-30'):
        for policy in ('common_12m','retire_12m'):
            for c,(auth,forecast) in enumerate(cells):
                cell=[index[i,policy,horizon,auth,forecast] for i in sorted(ids)]
                counts.append(dict(horizon=horizon,policy=policy,authority=auth,forecast=forecast,n=len(cell),
                    **{k:sum(r[k] for r in cell) for k in outcomes},
                    cash_and_floor=sum(r['cash_service'] and not r['board']['first_floor_gap'] for r in cell) if auth=='june' else '',
                    joint_and_floor=sum(r['joint_success'] and not r['board']['first_floor_gap'] for r in cell) if auth=='june' else ''))
            for before,after in contrasts:
                d={}
                for k in outcomes:d[k]=Counter()
                misses=Counter()
                for i in sorted(ids):
                    a=index[i,policy,horizon,*cells[before]]
                    b=index[i,policy,horizon,*cells[after]]
                    assert a['path_sha256']==b['path_sha256']
                    for k in outcomes:d[k][(bool(a[k]),bool(b[k]))]+=1
                    if a['cash_service']!=b['cash_service'] or a['joint_success']!=b['joint_success']:
                        fd,fk,fs,fa=first_failure(b)
                        ad,ak,as_,aa=first_failure(a)
                        transitions.append(dict(horizon=horizon,policy=policy,id=i,
                            before='_'.join(cells[before]),after='_'.join(cells[after]),actual_put=b['realized_put_fraction'],
                            cash_before=a['cash_service'],cash_after=b['cash_service'],joint_before=a['joint_success'],joint_after=b['joint_success'],
                            failure_before=ad,kind_before=ak,security_before=as_,shortfall_before=aa,
                            failure_after=fd,kind_after=fk,security_after=fs,shortfall_after=fa))
                    if a['cash_service'] and not b['cash_service']:
                        _,kind,sec,_=first_failure(b)
                        misses[kind,sec]+=1
                for k,n in d.items():
                    pairs.append(dict(horizon=horizon,policy=policy,before='_'.join(cells[before]),after='_'.join(cells[after]),outcome=k,
                        gain=n[False,True],loss=n[True,False],both_succeed=n[True,True],both_fail=n[False,False]))
                for (kind,sec),n in sorted(misses.items()):
                    missed.append(dict(horizon=horizon,policy=policy,before='_'.join(cells[before]),after='_'.join(cells[after]),
                        first_missed=kind,security=sec,count=n))
    write_csv(args.out/'attainment.csv',counts);write_csv(args.out/'paired_changes.csv',pairs)
    write_csv(args.out/'transitions.csv',transitions);write_csv(args.out/'new_cash_failures.csv',missed)
    info={'futures':len(ids),'trajectories':len(rows)//2,'endpoints':len(rows),'archived_endpoints_exact_all_original_fields':reference,
          'fixed50_equals_informed_endpoints_in_actual_half_futures':matches,
          'max_abs_cash_residual_usd':max(abs(r['max_cash_residual']) for r in rows)}
    (args.out/'verification.json').write_text(json.dumps(info,indent=2)+'\n')
    print(json.dumps(info))


if __name__=='__main__':
    main()
