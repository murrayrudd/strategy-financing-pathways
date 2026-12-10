"""Bounded management-timing diagnostic, using the joint June/fixed50 cell."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
import json
import sys


def one(case):
    from board_rules import PreserveAnnualFreeCash
    from rdm_design import assumptions,future,POLICIES,external_path
    from simulation import path_digest
    from rdm_run import flatten
    settings=replace(assumptions(case,'continuation'),planning_put_fraction=.5)
    path=external_path(case)
    digest=path_digest(path)
    rows=[]
    for p in [p for p in POLICIES if p.name in ('common_12m','retire_12m')]:
        sim=PreserveAnnualFreeCash(future(case),p,settings,external_path=path,external_digest=digest)
        result=sim.run()
        assert result['max_cash_reconciliation_residual']<.01
        for row in flatten(result,'continuation',0):
            state=result['snapshots'][row['horizon']]
            row['board']=state.get('terminal',state)['board']
            rows.append(row)
    return {'id':case['id'],'rows':rows}


if __name__=='__main__':
    parser=ArgumentParser();parser.add_argument('--engine',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--workers',type=int,default=7)
    a=parser.parse_args();sys.path.insert(0,str(a.engine.resolve()))
    cases=json.loads((a.engine/'data/rdm_main.json').read_text())[::16]
    a.output.mkdir(parents=True,exist_ok=True)
    remaining=[c for c in cases if not (a.output/(c['id']+'.json')).exists()]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for r in pool.map(one,remaining):
            dest=a.output/(r['id']+'.json');tmp=dest.with_suffix('.tmp')
            tmp.write_text(json.dumps(r,default=float,separators=(',',':'))+'\n')
            tmp.replace(dest)
