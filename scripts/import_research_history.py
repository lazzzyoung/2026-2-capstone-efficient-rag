"""One-time retrospective import. Does not backdate commits or run experiments."""
from pathlib import Path
import json,subprocess
ROOT=Path(__file__).resolve().parents[1]
def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()
def add_commit(paths,subject,body):
    for i in range(0,len(paths),80):git('add','-f','--',*paths[i:i+80])
    git('commit','-m',subject,'-m',body)
    sha=git('rev-parse','HEAD');print(sha[:10],subject,flush=True);return sha
def main():
    if subprocess.run(['git','rev-parse','--verify','HEAD'],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:
        raise SystemExit('Repository already has commits; refusing to import twice.')
    subprocess.run(['python3','scripts/verify_repository.py'],cwd=ROOT,check=True)
    setup=['README.md','CONTRIBUTING.md','THIRD_PARTY.md','AGENTS.md','.gitignore','.gitattributes','docs/REPRODUCIBILITY.md','scripts/prepare_repository.py','scripts/import_research_history.py']
    setup += [str(p.relative_to(ROOT)) for p in sorted((ROOT/'docs/repository').glob('*.json'))]
    add_commit(setup,'chore(repo): RAG 연구 저장소와 실험별 커밋 규칙 설정','기존 캡스톤과 독립된 RAG 프로젝트 저장소.\n누적 연구 자료를 실험별로 최초 등록하며 커밋 날짜를 소급하지 않는다.\n\nImport-Mode: retrospective-snapshot')
    rows=[]
    for group in json.loads((ROOT/'docs/repository/import_plan.json').read_text()):
        kind='docs' if group['scope'] in ('presentation','report','research-reports') else 'exp'
        msg=f"{kind}({group['scope']}): {group['subject']}"
        body=f"보존된 코드와 프로토콜 및 결과를 실험 단위로 등록한다. 당시의 단계별 수정 내역을 재현한 커밋은 아니다.\n\nExperimental-Period: {group['experiment_period']}\nImport-Mode: retrospective-snapshot\nFiles: {len(group['paths'])}"
        sha=add_commit(group['paths'],msg,body)
        rows.append((group,sha,msg))
    text='# 실험 순서와 커밋 내역\n\n각 행은 등록 시점에 보존된 실험 스냅샷입니다. 기간은 연구 자료의 실험 식별 기간이며 Git 커밋 날짜와 구분합니다. 초기 커밋부터 단계별 실행 가능성을 보장하는 과거 개발 이력이 아닙니다. 전체 분석은 최신 커밋에서 확인합니다.\n\n| 실험 기간 | 내용 | 커밋 |\n|---|---|---|\n'
    for g,sha,msg in rows:text+=f"| {g['experiment_period']} | {g['subject']} | [{sha[:10]}](https://github.com/lazzzyoung/rag-context-study/commit/{sha}) |\n"
    (ROOT/'docs/EXPERIMENT_HISTORY.md').write_text(text)
    add_commit(['docs/EXPERIMENT_HISTORY.md'],'docs(history): 실험별 커밋과 연구 진행 순서 연결','실제 생성된 커밋 SHA를 실험 목록과 연결한다.')
if __name__=='__main__':main()
