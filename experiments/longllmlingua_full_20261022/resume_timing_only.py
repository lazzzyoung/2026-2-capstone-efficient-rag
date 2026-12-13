"""Resume only frozen repeated timing; never invoke full quality evaluation."""
import run as study
from shared import *
import fcntl, traceback, shutil, html
R=FULL/'results'
DEST=PROJECT/'output/2026-10-23/LongLLMLingua'

def publish(state, **extra):
    active=state in ('starting','timing_running')
    st=dict(state=state,scope='timing_only',updated_at=now(),pid=os.getpid(),process_running=active,
            timing_completed=count_records(R/'timing.jsonl'),timing_total=384,
            quality_completed=count_records(R/'details.jsonl'),quality_total=8756,
            full_quality_resumed=False,**extra)
    writejson(R/'status.json',st)
    data=DEST/'자료';data.mkdir(parents=True,exist_ok=True)
    for src in (R/'status.json',R/'timing_summary.json',FULL/'protocol.json'):
        if src.exists():shutil.copy2(src,data/src.name)
    names={'starting':'시간 측정 재개','timing_running':'반복 시간 측정 중','timing_complete':'반복 시간 측정 완료','failed':'실행 중단'}
    body=f'<h1>LongLLMLingua 반복 시간 평가</h1><p>{names[state]} · {st["timing_completed"]}/384회</p><p>32질문 × 네 설정 × 세 번 반복. CPU 1스레드로 측정하며, 각 질문의 세 번 중앙값에서 평균과 p95를 계산합니다.</p><p>품질 결과는 기존 24질문의 96건입니다. 2,189질문 전체 품질 평가는 이번 실행에 포함하지 않습니다. 384회 완료 후 작업을 종료합니다.</p>'
    if state=='timing_complete':
        s=json.loads((R/'timing_summary.json').read_text())
        body+='<table><tr><th>설정</th><th>평균 압축 시간</th><th>p95</th></tr>'
        for key,_,_ in METHODS:
            v=s['methods'][key];body+=f'<tr><td>{LABEL[key]}</td><td>{v["mean_seconds"]:.3f}초</td><td>{v["p95_seconds"]:.3f}초</td></tr>'
        body+='</table><p>문서 점수 계산·선택·토큰 삭제를 포함합니다. 검색·모델 로딩·최종 프롬프트 조립·답변 생성은 제외합니다. 시간 표본 32질문과 품질 표본 24질문은 구분합니다.</p><p><a href="자료/timing_summary.json">시간 집계 원자료</a></p>'
    body+='<p><a href="../../2026-10-15/LongLLMLingua/index.html">24질문 품질 평가·수정 가설·적용 분석</a> · <a href="자료/protocol.json">고정 실험 조건</a> · <a href="자료/status.json">실행 상태</a></p>'
    refresh='<meta http-equiv="refresh" content="60">' if active else ''
    page=f'<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{refresh}<title>LongLLMLingua 반복 시간 평가</title><style>body{{background:#172126;color:#edf4f4;font:18px/1.8 sans-serif;max-width:1000px;margin:50px auto;padding:24px}}a{{color:#65d9c1}}table{{width:100%;border-collapse:collapse}}td,th{{text-align:left;padding:16px;border-bottom:1px solid #52636c}}</style><main>{body}</main></html>'
    tmp=DEST/'index.tmp';tmp.write_text(page);os.replace(tmp,DEST/'index.html')
    print(json.dumps(st,ensure_ascii=False),flush=True)

if __name__=='__main__':
    lock=(FULL/'run.lock').open('a')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise SystemExit('Another worker is active.')
    study.publish=publish
    try:
        p=json.loads((FULL/'protocol.json').read_text());study.verify(p)
        for name in ['timing','fixed_timing']:recover(R/(name+'.jsonl'))
        quality_hash=sha(R/'details.jsonl')
        writejson(R/'timing_resume_manifest.json',dict(started_at=now(),scope='timing_only',quality_sha256=quality_hash,wrapper_sha256=sha(Path(__file__)),protocol_sha256=sha(FULL/'protocol.json')))
        qs,chunks,_=load_data();byid={q['query_id']:q for q in qs}
        publish('starting');study.timing(p,byid,chunks)
        rows=records(R/'timing.jsonl')
        expected={(qid,name,rep) for qid in p['timing']['query_ids'] for name,_,_ in METHODS for rep in range(3)}
        assert len(rows)==384 and {(r['query_id'],r['method'],r['repeat']) for r in rows}==expected
        assert sha(R/'details.jsonl')==quality_hash
        assert len(records(R/'fixed_timing.jsonl'))==3840
        writejson(R/'timing_resume_validation.json',dict(status='passed',timing_calls=384,questions=32,settings=4,repeats=3,quality_unchanged=True,finished_at=now()))
        publish('timing_complete',validation='passed')
    except Exception as e:
        traceback.print_exc();publish('failed',error=repr(e));raise
    finally:fcntl.flock(lock,fcntl.LOCK_UN)
