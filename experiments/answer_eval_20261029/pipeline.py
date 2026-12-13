"""Sequential timing then generation; preserve all logs and resumable records."""
from pathlib import Path
import subprocess,json,datetime,os
H=Path(__file__).resolve().parent;R=H.parents[1];O=H/'results'
def main():
 stages=[('long_preprocessing',R/'experiments/longllmlingua_study/.venv/bin/python',H/'benchmark_long.py'),('answer_generation',R/'experiments/car/.venv/bin/python',H/'run.py')]
 for name,python,script in stages:
  state={'stage':name,'started_at':datetime.datetime.now().astimezone().isoformat(),'pid':os.getpid()};(O/'pipeline_status.json').write_text(json.dumps(state,indent=2));print('STAGE',name,flush=True)
  with (O/(name+'.log')).open('a') as log:
   completed=subprocess.run([str(python),'-u',str(script)],cwd=R,stdout=log,stderr=subprocess.STDOUT)
  if completed.returncode:
   state.update(state='failed',returncode=completed.returncode);(O/'pipeline_status.json').write_text(json.dumps(state,indent=2));raise SystemExit(completed.returncode)
 (O/'pipeline_status.json').write_text(json.dumps({'stage':'complete','completed_at':datetime.datetime.now().astimezone().isoformat()},indent=2));print('ALL COMPUTE COMPLETE',flush=True)
if __name__=='__main__':main()
