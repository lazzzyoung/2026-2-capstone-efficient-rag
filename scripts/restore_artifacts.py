"""Restore exact archived research records without overwriting different files."""
from pathlib import Path
import gzip, hashlib, json, os, tempfile

ROOT=Path(__file__).resolve().parents[1]
def target(name):
    p=(ROOT/name).resolve()
    if not p.is_relative_to(ROOT):raise ValueError('Path outside repository')
    return p
def main():
    restored=0
    for row in json.loads((ROOT/'docs/repository/archives.json').read_text()):
        dst=target(row['path']);src=target(row['archive'])
        data=gzip.decompress(src.read_bytes())
        if len(data)!=row['bytes'] or hashlib.sha256(data).hexdigest()!=row['sha256']:raise ValueError(f'Invalid archive: {src.relative_to(ROOT)}')
        if dst.exists():
            if hashlib.sha256(dst.read_bytes()).hexdigest()!=row['sha256']:raise FileExistsError(f'Refusing to overwrite: {dst.relative_to(ROOT)}')
            continue
        dst.parent.mkdir(parents=True,exist_ok=True)
        fd,temp=tempfile.mkstemp(dir=dst.parent)
        try:
            with os.fdopen(fd,'wb') as f:f.write(data)
            os.replace(temp,dst)
        finally:
            if os.path.exists(temp):os.unlink(temp)
        restored+=1
    print(f'Restored {restored} archives; all archived SHA-256 values verified.')
if __name__=='__main__':main()
