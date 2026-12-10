"""Report first-day dependence, joint-case details and the first debt shortfall in main_0032."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import replace
from pathlib import Path
import csv
import json
import sys


def write(name,rows):
    with name.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


if __name__=='__main__':
    parser=ArgumentParser();parser.add_argument('--engine',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    sys.path.insert(0,str(args.engine.resolve()))
    from board_rules import BoardSimulation
    from rdm_design import future,external_path,assumptions,POLICIES
    from simulation import path_digest
    inputs=json.loads((args.engine/'data/rdm_main.json').read_text())[::16]
    cases={c['id']:c for c in inputs}
    write(args.out/'case_inputs.csv',inputs)
    with (args.out/'endpoints.csv').open() as f:
        z=[r for r in csv.DictReader(f) if r['horizon']=='2033-06-30']
    restricted=[r for r in z if (r['authority'],r['forecast'])==('june','fixed50')]
    examples=[];early=[]
    for p in ('common_12m','retire_12m'):
        strict={r['id']:r for r in restricted if r['policy']==p}
        ref={r['id']:r for r in z if (r['policy'],r['authority'],r['forecast'])==(p,'pooled','informed')}
        immediate={i for i,r in strict.items() if r['first_cash_failure_date']=='2026-07-01'}
        for i in immediate:
            assert not cases[i]['foreign_available'] and not cases[i]['late_loan']
        late_ids=set(strict)-immediate
        early.append(dict(policy=p,immediate_failures=len(immediate),remaining_n=len(late_ids),
            remaining_pooled_cash=sum(ref[i]['cash_service']=='True' for i in late_ids),
            remaining_june_fixed_cash=sum(strict[i]['cash_service']=='True' for i in late_ids)))
        for i,r in strict.items():
            if r['joint_success']=='True':
                examples.append(dict(id=i,policy=p,underlying_annual_trend=cases[i]['cagr'],put_fraction=cases[i]['put_fraction'],
                    renewal=cases[i]['renewal'],distribution_regime=cases[i]['legal_regime'],common_backing=r['common_backing_per_share'],
                    satoshis_per_share=float(r['Bitcoin_per_economic_share'])*1e8))
    write(args.out/'opening_case_check.csv',early);write(args.out/'joint_cases.csv',examples)
    class Witness(BoardSimulation):
        def pay_debt(self,amount,kind,k=None,principal=False):
            if self.debt_shortfall is None:
                before=dict(date=str(self.day),kind=kind,security=k,requested=amount,unrestricted=self.liq.free,
                    reserve=self.liq.reserve,cash=self.liq.cash,required_floor=self.floor(),economic_shares=self.economic_common())
            else:before=None
            super().pay_debt(amount,kind,k,principal)
            if before and self.debt_shortfall:
                self.witness={**before,'shortfall':self.debt_shortfall['amount_usd']}
    c=cases['main_0032'];path=external_path(c)
    p=next(p for p in POLICIES if p.name=='common_12m')
    s=Witness(future(c),p,replace(assumptions(c,'continuation'),planning_put_fraction=.5),external_path=path,external_digest=path_digest(path))
    s.run();(args.out/'main_0032_first_shortfall.json').write_text(json.dumps(s.witness,default=float,indent=2)+'\n')
