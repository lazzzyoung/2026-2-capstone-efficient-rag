"""One sequential worker: CPU compression -> prep -> timing -> answers -> analysis."""
from pathlib import Path
import datetime
import fcntl
import hashlib
import json
import os
import subprocess
import sys

H = Path(__file__).resolve().parent
R = H.parents[1]
O = H / 'results'


def main():
    lock = (H / 'run.lock').open('w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit('평가 프로세스가 이미 실행 중입니다.')
    watched = list(H.glob('*.py')) + [H / 'sample.json']
    watched += list((R / 'experiments/recomp_order_20261110').glob('*.py'))
    watched += [R / 'experiments/recomp_order_20261110/protocol.json', R / 'experiments/recomp_order_20261110/positions.json']
    watched += [R / p for p in ['experiments/recomp/selector.py', 'experiments/recomp/common.py',
                 'experiments/car/car.py', 'experiments/taak_study/variant.py',
                 'experiments/longllmlingua_study/common.py', 'experiments/longllmlingua_study/traced.py',
                 'experiments/longllmlingua_study/run_study.py', 'experiments/answer_pilot_20261029/tokenizer_local.py']]
    hashes = {str(p.relative_to(R)): hashlib.sha256(p.read_bytes()).hexdigest() for p in watched}
    frozen = O / 'code_manifest.json'
    if frozen.exists():
        assert json.loads(frozen.read_text()) == hashes, 'Frozen code changed; do not mix runs.'
    else:
        frozen.write_text(json.dumps(hashes, indent=2))
    python = R / 'experiments/car/.venv/bin/python'
    long_python = R / 'experiments/longllmlingua_study/.venv/bin/python'
    stages = [('long_inputs', long_python, H / 'long_inputs.py'),
              ('prepare', python, H / 'prepare.py'), ('preprocessing', python, H / 'benchmark.py'),
              ('answer_generation', python, H / 'run.py'), ('analysis', python, H / 'analyze.py'),
              ('cohort_report', python, H / 'cohort_report.py'),
              ('recomp_order', python, R / 'experiments/recomp_order_20261110/pipeline.py')]
    for name, interpreter, script in stages:
        marker = O / (name + '.done.json')
        if marker.exists():
            continue
        if (H / 'STOP').exists():
            state = {'stage': name, 'state': 'paused', 'pid': os.getpid()}
            (O / 'pipeline_status.json').write_text(json.dumps(state)); return
        for rel, digest in hashes.items():
            assert hashlib.sha256((R / rel).read_bytes()).hexdigest() == digest, rel
        state = {'stage': name, 'state': 'running', 'pid': os.getpid(),
                 'started_at': datetime.datetime.now().astimezone().isoformat()}
        (O / 'pipeline_status.json').write_text(json.dumps(state, indent=2))
        print('STAGE', name, flush=True)
        if name == 'prepare' and (O / 'requests.jsonl').exists():
            assert (O / 'jobs.jsonl').exists() and (H / 'protocol.json').exists()
            code = 0
        else:
            with (O / (name + '.log')).open('a') as log:
                result = subprocess.run([str(interpreter), '-u', str(script)], cwd=R, stdout=log, stderr=subprocess.STDOUT)
            code = result.returncode
        if code:
            state.update(state='paused' if code == 75 else 'failed', returncode=code)
            (O / 'pipeline_status.json').write_text(json.dumps(state, indent=2)); raise SystemExit(code)
        marker.write_text(json.dumps({'completed_at': datetime.datetime.now().astimezone().isoformat()}))
    (O / 'pipeline_status.json').write_text(json.dumps({'stage': 'complete', 'state': 'complete',
        'completed_at': datetime.datetime.now().astimezone().isoformat()}, indent=2))


if __name__ == '__main__':
    main()
