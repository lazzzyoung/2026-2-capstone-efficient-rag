"""Verify initial research import content without inference or network access."""
from pathlib import Path
import gzip,hashlib,json,re
ROOT=Path(__file__).resolve().parents[1]
def main():
    rows=json.loads((ROOT/'docs/repository/file_manifest.json').read_text())
    archives={r['path']:r['archive'] for r in json.loads((ROOT/'docs/repository/archives.json').read_text())}
    failures=[];credentials=[]
    patterns=[rb'(?<![A-Za-z0-9])gh[pousr]_[A-Za-z0-9]{30,}',rb'github_pat_[A-Za-z0-9_]{40,}',rb'AKIA[A-Z0-9]{16}',rb'(?<![A-Za-z0-9])sk-(?:proj-)?[A-Za-z0-9_-]{30,}',rb'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----']
    for row in rows:
        name=row['path']
        if name in archives:data=gzip.decompress((ROOT/archives[name]).read_bytes())
        else:data=(ROOT/name).read_bytes()
        if hashlib.sha256(data).hexdigest()!=row['sha256'] or len(data)!=row['bytes']:failures.append(name)
        if any(re.search(p,data) for p in patterns):credentials.append(name)
    if failures or credentials:
        print(json.dumps({'hash_mismatch_paths':failures,'potential_credential_paths':credentials},ensure_ascii=False,indent=2));raise SystemExit(1)
    print(f'PASS: {len(rows)} original files verified; {len(archives)} archives; no high-confidence credential patterns found.')
if __name__=='__main__':main()
