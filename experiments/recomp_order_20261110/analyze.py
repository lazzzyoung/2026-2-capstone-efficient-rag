"""Paired ablation analysis, retaining truncations and auditing common timing rows."""
from pathlib import Path
import hashlib,html,json
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[1];O=H/'results';OUT=R/'output/2026-11-10/RECOMP문장배치실험'
def read(p):return [json.loads(l) for l in p.open()]
def main():
    cfg=json.loads((H/'protocol.json').read_text());req=read(O/'requests.jsonl');answers=read(O/'answers.jsonl');pre=read(O/'preprocessing.jsonl');jobs=read(O/'jobs.jsonl')
    assert (O/'completed.json').exists() and len(answers)==len(jobs)==200 and len(pre)==len(req)==200
    byjob={a['job_id']:a for a in answers};prep={(p['query_id'],p['method']):p for p in pre};run=json.loads((O/'run_manifest.json').read_text())
    assert len(byjob)==len(answers) and len(prep)==len(pre)
    assert run['protocol_sha256']==hashlib.sha256((H/'protocol.json').read_bytes()).hexdigest()
    assert run['requests_sha256']==hashlib.sha256((O/'jobs.jsonl').read_bytes()).hexdigest()
    for rel,d in cfg['source_sha256'].items():assert hashlib.sha256((R/rel).read_bytes()).hexdigest()==d
    rows=[];excluded=set()
    for r in req:
        a=byjob[r['generation_job']];p=prep[r['query_id'],r['method']];srv=a['server']
        assert a['valid'] and a['token_count_match'] and p['prompt_parity'] and srv.get('prompt_eval_cached_count')==0
        assert a['prompt_sha256']==r['prompt_sha256'] and a['query_id']==r['query_id']
        assert a['runtime_state']['models'][0]['digest']==run['model_tag']['digest'] and a['runtime_state']['models'][0]['context_length']==cfg['num_ctx']
        parts=sum(srv[k] for k in ['load_duration','prompt_eval_duration','eval_duration'])/1e9
        if abs(parts-a['client_wall_seconds'])>max(1,a['client_wall_seconds']*.05):excluded.add(r['query_id'])
        row={k:v for k,v in r.items() if k!='prompt'}
        row.update(prediction=a['prediction'],em=a['em'],f1=a['f1'],input_tokens=srv['prompt_eval_count'],output_tokens=srv['eval_count'],output_truncated=a['output_truncated'],preprocess_seconds=p['online_preprocess_ms']/1000,selector_seconds=p['selection_ms']/1000,client_generation_seconds=a['client_wall_seconds'],measured_sum_seconds=p['online_preprocess_ms']/1000+a['client_wall_seconds'])
        rows.append(row)
    by={(r['query_id'],r['method']):r for r in rows};ids=cfg['query_ids'];methods=cfg['methods'];base,variant=methods
    for q in ids:
        a,b=by[q,base],by[q,variant]
        assert sorted(a['sids'])==sorted(b['sids']) and a['evidence_kept']==b['evidence_kept'] and a['input_tokens']==b['input_tokens']
    rng=np.random.default_rng(20261110);types=sorted({by[q,base]['question_type'] for q in ids})
    samples=np.concatenate([rng.choice(ix,(10000,len(ix)),replace=True) for t in types if len(ix:=np.array([i for i,q in enumerate(ids) if by[q,base]['question_type']==t]))],axis=1)
    summary={};differences={}
    for m in methods:
        rr=[by[q,m] for q in ids];tt=[r for r in rr if r['query_id'] not in excluded]
        summary[m]={'n':100,'em_correct':int(sum(r['em'] for r in rr)),'f1':float(np.mean([r['f1'] for r in rr])),'input_tokens':float(np.mean([r['input_tokens'] for r in rr])),'all_gold':sum(r['all_evidence'] for r in rr),'fact_recall':float(np.mean([r['fact_recall'] for r in rr])),'truncated_outputs':sum(r['output_truncated'] for r in rr),'timing_n':len(tt),'time':{k:{'mean':float(np.mean([r[k] for r in tt])),'p95':float(np.percentile([r[k] for r in tt],95))} for k in ['preprocess_seconds','selector_seconds','client_generation_seconds','measured_sum_seconds']}}
    for metric in ['em','f1']:
        d=np.array([by[q,variant][metric]-by[q,base][metric] for q in ids]);differences[metric]={'mean':float(d.mean()),'ci95':np.percentile(d[samples].mean(axis=1),[2.5,97.5]).tolist()}
    wins=[q for q in ids if by[q,variant]['em']>by[q,base]['em']];losses=[q for q in ids if by[q,variant]['em']<by[q,base]['em']]
    old={r['query_id']:r for r in read(R/'experiments/answer_eval100_20261103/results/logical_results.jsonl') if r['method']==base}
    repeat_changes=[q for q in ids if old[q]['prediction']!=by[q,base]['prediction']]
    data={'methods':summary,'differences':differences,'wins':wins,'losses':losses,'excluded_timing_ids':sorted(excluded),'fresh_baseline_vs_historical_prediction_changed':repeat_changes,'fresh_baseline_vs_historical_em_changed':[q for q in ids if old[q]['em']!=by[q,base]['em']],'same_sentence_multiset_all':True,'same_tokens_all':True,'same_evidence_all':True,'generation_repeats':1,'scope':'exploratory original100, fresh baseline and variant'}
    OUT.mkdir(parents=True,exist_ok=True)
    for dest in [O,OUT]:
        (dest/'summary.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
        (dest/'logical_results.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    labels={base:'관련성 점수순',variant:'기사별 원문 순서'}
    trs=[]
    for m,s in summary.items():
        t=s['time'];trs.append(f"<tr><td>{labels[m]}</td><td>{s['em_correct']}/100</td><td>{s['f1']*100:.2f}</td><td>{s['input_tokens']:.2f}</td><td>{s['all_gold']}/100</td><td>{s['fact_recall']*100:.2f}%</td><td>{t['selector_seconds']['mean']:.4f}/{t['selector_seconds']['p95']:.4f}</td><td>{t['measured_sum_seconds']['mean']:.2f}/{t['measured_sum_seconds']['p95']:.2f}</td></tr>")
    examples=[]
    for kind,qs in [('오답에서 정답',wins),('정답에서 오답',losses)]:
        for q in qs[:3]:
            a,b=by[q,base],by[q,variant]
            examples.append(f"<section><h3>{kind} · 질문 {q}</h3><p>{html.escape(a['question'])}</p><p>정답: {html.escape(a['gold_answer'])}</p><p>관련성 점수순: {html.escape(a['prediction'])}<br>기사별 원문 순서: {html.escape(b['prediction'])}</p><p>동일한 문장·제목·입력 토큰을 사용했다. 문장 순서 외에도 단일 생성의 변동 가능성이 있어 원인을 확정하지 않는다.</p></section>")
    d=differences['em'];body=f'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RECOMP 문장 배치 실험</title><style>body{{background:#172126;color:#f5f7f4;font:17px/1.8 Arial,sans-serif;max-width:1200px;margin:auto;padding:36px}}h1,h2{{color:#65dcc0}}table{{border-collapse:collapse;width:100%}}td,th{{padding:12px;border-bottom:1px solid #42555f;text-align:left}}.scroll{{overflow:auto}}p{{color:#c1cdd2}}</style>
    <h1>RECOMP 문장 배치 실험</h1><p>기존 공통100질문을 사용한 탐색 실험. 공식 추출 모델과 로컬 동일 기사 중복 제거 설정으로 선택한 문장·제목은 그대로 유지했다. 비교 조건은 관련성 점수순과 기사별 원문 순서다. 기사 묶음은 선택 문장의 최고 점수가 높은 순서, 기사 안에서는 실제 원문의 문자 위치 순서다.</p>
    <p>두 조건 모두 새로 생성했으며, 기존24/100의 과거 답변을 비교 조건으로 재사용하지 않았다. Llama 3.2 3B Q4_K_M, 동일 프롬프트, temperature=0, seed=20261029, 출력64토큰 제한, 입력 캐시 초기화. 질문별 조건 실행 순서는 교대했다.</p>
    <div class="scroll"><table><tr><th>배치</th><th>EM</th><th>F1</th><th>입력 토큰</th><th>모든 근거</th><th>평균 근거</th><th>선택 평균/p95 초</th><th>준비+생성 평균/p95 초</th></tr>{''.join(trs)}</table></div>
    <p>변경 방식만 정답 {len(wins)}개, 기존 방식만 정답 {len(losses)}개. EM 차이 {d['mean']*100:+.2f}%p, 질문 유형별 대응 bootstrap 95% 구간 [{d['ci95'][0]*100:+.2f}, {d['ci95'][1]*100:+.2f}]%p. 질문 간 주제 의존성 및 생성 반복 변동은 이 구간에 포함되지 않는다.</p>
    <p>모든 질문에서 선택 문장 집합·근거 보존·실제 입력 토큰이 동일했다. 시간은 기록 검증을 통과한 공통 {100-len(excluded)}질문이며, 별도 측정한 온라인 입력 준비와 생성 호출 시간의 합이다. 최초 검색과 오프라인 문장 벡터화는 포함하지 않는다.</p>
    <p>같은 기존 설정을 재실행했을 때 과거와 출력이 달랐던 질문은 {len(repeat_changes)}개다. 결과를 이미 살펴본 질문에서의 사후 가설 검증이므로 새로운 질문에서 재확인이 필요하다. 출력 제한에 도달한 답변도 제외하지 않았다.</p><h2>답변이 달라진 사례</h2>{''.join(examples)}</html>'''
    (OUT/'index.html').write_text(body)
    print(json.dumps(data,ensure_ascii=False))
if __name__=='__main__':main()
