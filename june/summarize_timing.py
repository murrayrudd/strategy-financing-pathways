"""Summarize paired follow-up timing outcomes against the main June/fixed-50% cell."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import csv
import json


def write(path,rows):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)


if __name__=='__main__':
    p=ArgumentParser();p.add_argument('--primary',type=Path,required=True);p.add_argument('--timing',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    base={}
    for f in a.primary.glob('june_*.json'):
        for r in json.loads(f.read_text())['rows']:
            if r['forecast']=='fixed50':base[(r['id'],r['policy'],r['horizon'])]=r
    matched=[]
    for f in sorted(a.timing.glob('*.json')):
        for r in json.loads(f.read_text())['rows']:
            key=(r['id'],r['policy'],r['horizon']);ref=base[key]
            assert r['path_sha256']==ref['path_sha256']
            fail=r['debt_shortfall'] or r['operating_shortfall'] or {}
            bothfloor=r['cash_service'] and not r['board']['first_floor_gap']
            record=dict(id=r['id'],policy=r['policy'],horizon=r['horizon'],path_sha256=r['path_sha256'],
                        first_failure_date=fail.get('date',''),first_failure_kind=fail.get('kind','operating_payment' if fail else ''),
                        first_failure_security=fail.get('security',''),shortfall_usd=fail.get('amount_usd',''),
                        cash_and_floor=bothfloor,first_floor_gap=r['board']['first_floor_gap'])
            for row in (ref,r):
                row['bitcoin_growth']=bool(row['cash_service'] and row['Bitcoin_per_economic_share']>846000/371603000)
            for v in ('cash_service','preferred_continuity','common_preservation','joint_success','bitcoin_growth'):
                record[v]=r[v];record[v+'_primary']=ref[v]
            matched.append(record)
    assert len(matched)==len(base)==500
    write(a.out/'timing_endpoints.csv',matched)
    counts=[]
    for h in ('2031-06-30','2033-06-30'):
        for p in ('common_12m','retire_12m'):
            records=[r for r in matched if (r['horizon'],r['policy'])==(h,p)]
            assert len(records)==125
            for v in ('cash_service','preferred_continuity','common_preservation','joint_success','bitcoin_growth'):
                n=Counter((r[v+'_primary'],r[v]) for r in records)
                counts.append(dict(horizon=h,policy=p,outcome=v,total=sum(r[v] for r in records),gain=n[False,True],loss=n[True,False],
                                   with_floor=sum(r['cash_and_floor'] for r in records) if v=='cash_service' else ''))
    write(a.out/'timing_paired.csv',counts)
