from pathlib import Path
import json
H=Path(__file__).resolve().parent;O=H/'results'
for file in ['pipeline_status.json','progress.json','frozen_choice.json']:
    p=O/file
    if p.exists():print(file,p.read_text())
for split in ['dev','test']:
    p=O/f'{split}_answers.jsonl'
    if p.exists():
        rows=[json.loads(l) for l in p.open()];print(split,'distinct answers:',len(rows),'mean wall:',sum(r['client_seconds'] for r in rows)/len(rows))
