"""Verify the delivered supplement, recalculate from retained records, or rerun in a fresh model copy."""
import argparse
import csv
import difflib
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def verify_files():
    for entry in (HERE/'SHA256SUMS.txt').read_text().splitlines():
        digest,name=entry.split('  ',1)
        if sha(HERE/name)!=digest:raise ValueError('Checksum differs: '+name)


def apply_patch(base_file, patch_file):
    """Apply the single audited, text-only unified diff, verifying context at every hunk."""
    old=base_file.read_text(encoding='utf-8').splitlines(keepends=True)
    diff=patch_file.read_text(encoding='utf-8').splitlines(keepends=True)
    result=[];cursor=0
    for line in diff[2:]:
        if line.startswith('@@'):
            match=re.match(r'@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@',line)
            if not match:raise ValueError('Invalid hunk')
            pos=int(match.group(1))-1
            if pos<cursor:raise ValueError('Overlapping hunks')
            result.extend(old[cursor:pos]);cursor=pos
        elif line[0] in ' -':
            if old[cursor]!=line[1:]:raise ValueError('Hunk context differs')
            if line[0]==' ':result.append(old[cursor])
            cursor+=1
        elif line.startswith('+'):
            result.append(line[1:])
        else:raise ValueError('Unexpected patch line')
    result.extend(old[cursor:])
    base_file.write_text(''.join(result), encoding='utf-8', newline='\n')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('verify','tables','rerun'),default='verify')
    p.add_argument('--release-model',type=Path,help='Materialized v2.0.0 model directory')
    p.add_argument('--work',type=Path,help='New working directory')
    p.add_argument('--workers',type=int,default=7)
    a=p.parse_args()
    verify_files()
    if a.mode=='verify':
        print('All distributed file checksums match.');return
    if not a.release_model or not a.work or a.work.exists() or a.workers<1:
        p.error('Specify --release-model, a new --work directory, and a positive worker count.')
    source=a.release_model.resolve();work=a.work.resolve()
    identity=json.loads((HERE/'release_identity.json').read_text())
    for name,digest in identity['source_files'].items():
        if sha(source/name)!=digest:raise ValueError('Source differs from v2.0.0: '+name)
    work.mkdir(parents=True)
    model=work/'model'
    shutil.copytree(source,model,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    apply_patch(model/'simulation.py',HERE/'simulation.patch')
    assert sha(model/'simulation.py')==identity['patched_simulation_sha256']
    primary=work/'primary';timing=work/'timing';out=work/'results'
    env=dict(os.environ);env.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    def call(name,*args,model_path=False):
        here_env=env.copy()
        if model_path:here_env['PYTHONPATH']=os.pathsep.join([str(model),here_env.get('PYTHONPATH','')])
        subprocess.run([sys.executable,str(HERE/name),*map(str,args)],env=here_env,check=True)
    call('test_board_rules.py','-q',model_path=True)
    if a.mode=='rerun':
        call('run_sensitivity.py','--engine',model,'--output',primary,'--workers',a.workers)
        call('timing_check.py','--engine',model,'--output',timing,'--workers',a.workers)
    else:
        for target,name in [(primary,'primary_groups.jsonl.gz'),(timing,'timing_groups.jsonl.gz')]:
            target.mkdir()
            with gzip.open(HERE/'records'/name,'rt') as f:
                for line in f:
                    record=json.loads(line)
                    (target/record['filename']).write_text(json.dumps(record['group'])+'\n')
    call('summarize.py','--records',primary,'--release',source,'--out',out)
    call('summarize_timing.py','--primary',primary,'--timing',timing,'--out',out)
    call('audit_examples.py','--engine',model,'--out',out)
    # CSV comparisons are insensitive to native line endings.
    for file in sorted((HERE/'results').iterdir()):
        retained=file.read_text()
        computed=(out/file.name).read_text()
        if computed!=retained:raise AssertionError('Reproduction differs: '+file.name)
    print('All twelve distributed result files reproduced.' if len(list(out.iterdir()))==12 else f'All {len(list(out.iterdir()))} distributed result files reproduced.')


if __name__=='__main__':
    main()
