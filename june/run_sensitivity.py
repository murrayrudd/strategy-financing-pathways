"""Run independent, matched policy/authority/forecast cells using the v2.0.0 engine."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import sys


def run_group(task):
    case, restricted, out = task
    from simulation import Simulation, path_digest
    from rdm_design import POLICIES, future, assumptions, external_path
    from rdm_run import flatten
    if restricted:
        from board_rules import BoardSimulation
    engine_class = BoardSimulation if restricted else Simulation
    path = external_path(case)
    digest = path_digest(path)
    rows = []
    for policy in [p for p in POLICIES if p.name in ('common_12m','retire_12m')]:
        for plan in ('informed','fixed50'):
            base = assumptions(case,'continuation')
            settings = replace(base,planning_put_fraction=None if plan=='informed' else .5)
            sim = engine_class(future(case),policy,settings,external_path=path,external_digest=digest)
            result = sim.run()
            assert result['max_cash_reconciliation_residual'] < .01
            for row in flatten(result,'continuation',0):
                snap = result['snapshots'][row['horizon']]
                snap = snap.get('terminal',snap)
                row.update(authority='june' if restricted else 'pooled',forecast=plan,
                           realized_put_fraction=case['put_fraction'],board=snap.get('board'))
                rows.append(row)
    payload = dict(id=case['id'],rows=rows)
    tmp=out.with_suffix('.tmp')
    tmp.write_text(json.dumps(payload,default=float,separators=(',',':'))+'\n')
    os.replace(tmp,out)
    return case['id']


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--engine',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--authority',choices=('pooled','june','both'),default='both')
    parser.add_argument('--workers',type=int,default=7)
    parser.add_argument('--ids',nargs='*')
    args=parser.parse_args()
    engine=args.engine.resolve()
    sys.path.insert(0,str(engine))
    cases=json.loads((engine/'data/rdm_main.json').read_text())[::16]
    assert len(cases)==125
    if args.ids:
        cases=[c for c in cases if c['id'] in args.ids]
    authorities=('pooled','june') if args.authority=='both' else (args.authority,)
    args.output.mkdir(parents=True,exist_ok=True)
    tasks=[(c,a=='june',args.output/f"{a}_{c['id']}.json") for a in authorities for c in cases]
    tasks=[task for task in tasks if not task[-1].exists()]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        pending=[pool.submit(run_group,task) for task in tasks]
        for i,job in enumerate(as_completed(pending),1):
            job.result()
            if i%10==0 or i==len(pending): print(f'{i}/{len(pending)} future groups complete',flush=True)


if __name__=='__main__':
    main()
