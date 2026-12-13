from pathlib import Path
import json
H=Path(__file__).resolve().parent
def render_progress():
 p=H/"results/answers.jsonl"
 return str(sum(1 for _ in p.open()) if p.exists() else 0)+" / 200 paired-order answer calls"
if __name__=="__main__":print(render_progress())
