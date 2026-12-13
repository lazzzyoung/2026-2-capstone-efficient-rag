"""Cohort analysis from completed runs only. Never infer outcomes from partial logs."""
from pathlib import Path
from collections import Counter
import base64, html, io, json, os, statistics, hashlib
import numpy as np

H = Path(__file__).resolve().parent
R = H.parents[1]
OLD = R / 'experiments/answer_eval100_20261103'
OUT = R / 'output/2026-11-10/질문확대분석'
LABELS = {'top5':'Top-5','top10':'Top-10','top18':'Top-18','top19':'Top-19','top20':'Top-20','top21':'Top-21','top22':'Top-22','top40':'Top-40','car_raw':'CAR','taak_wide':'TAA-k','recomp_dedup5746':'RECOMP','long_reduced50':'LongLLMLingua'}
MAIN = ['top5','top10','top18','top20','top40','car_raw','taak_wide','recomp_dedup5746','long_reduced50']
def read(p): return [json.loads(x) for x in p.open()]
def save(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2))
def avg(xs): return float(np.mean(xs)) if len(xs) else None
def table(headers, rows):
    return '<div class="scroll"><table><tr>'+''.join('<th>'+html.escape(str(x))+'</th>' for x in headers)+'</tr>'+''.join('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)+'</table></div>'

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    sample=json.loads((H/'sample.json').read_text())
    for rel,digest in sample['historical_source_sha256'].items(): assert hashlib.sha256((R/rel).read_bytes()).hexdigest()==digest
    rows=read(OLD/'results/logical_results.jsonl')
    new_complete=(H/'results/validation.json').exists()
    if new_complete:
        assert json.loads((H/'results/validation.json').read_text())['complete_questions']==100
        rows+=read(H/'results/logical_results.jsonl')
    by={(r['query_id'],r['method']):r for r in rows}
    assert len(by)==len(rows)
    retrieval={q['query_id']:q for q in read(R/'experiments/car/results/multihop_top40/retrievals.jsonl')}
    cohorts={'최초24':sample['retained_previous24'],'추가76':sample['additional76']}
    if new_complete: cohorts['신규100']=sample['query_ids']
    cum={'누적24':sample['retained_previous24'],'누적100':sample['previous100']}
    if new_complete: cum['누적200']=sample['previous100']+sample['query_ids']
    methods=json.loads((OLD/'protocol.json').read_text())['methods']
    if new_complete: methods=sorted(set(methods)&set(json.loads((H/'protocol.json').read_text())['methods']),key=lambda m:(0,int(m[3:])) if m.startswith('top') else (1,m))
    types=sorted({retrieval[q]['question_type'] for ids in cohorts.values() for q in ids})
    rng=np.random.default_rng(20261110)
    def indices(ids):
        return np.concatenate([rng.choice(ix,(10000,len(ix)),replace=True) for t in types if len(ix:=np.array([i for i,q in enumerate(ids) if retrieval[q]['question_type']==t]))],axis=1)
    summaries={}; features={}; boot_indices={}
    for name,ids in {**cohorts,**cum}.items():
        ix=indices(ids);boot_indices[name]=ix;summaries[name]={}
        for m in methods:
            rs=[by[q,m] for q in ids];em=np.array([r['em'] for r in rs]);f1=np.array([r['f1'] for r in rs]);boot=em[ix].mean(axis=1)
            summaries[name][m]={'n':len(ids),'correct':int(em.sum()),'em':float(em.mean()),'f1':float(f1.mean()),'em_ci95':np.percentile(boot,[2.5,97.5]).tolist(),
                'input_tokens':avg([r['input_tokens'] for r in rs]),'all_gold':avg([r['all_evidence'] for r in rs]),'fact_recall':avg([r['fact_recall'] for r in rs]),
                'by_type':{t:{'n':len(sub:=[r for r in rs if r['question_type']==t]),'em':avg([r['em'] for r in sub]),'f1':avg([r['f1'] for r in sub])} for t in types},
                'by_top40_gold':{str(g):{'n':len(sub:=[r for r in rs if by[r['query_id'],'top40']['all_evidence']==g]),'em':avg([r['em'] for r in sub])} for g in [0,1]}}
        title_sets=[{x['doc_id'] for x in retrieval[q]['top40']} for q in ids]
        features[name]={'n':len(ids),'types':dict(Counter(retrieval[q]['question_type'] for q in ids)),
            'gold_fact_counts':dict(Counter(len(retrieval[q]['gold_fact_chunk_options']) for q in ids)),
            'mean_gold_facts':avg([len(retrieval[q]['gold_fact_chunk_options']) for q in ids]),
            'question_words':avg([len(retrieval[q]['query'].split()) for q in ids]),
            'answer_distribution':dict(Counter(retrieval[q]['answer'].strip().lower() for q in ids)),
            'top20_all_gold':avg([by[q,'top20']['all_evidence'] for q in ids]),'top40_all_gold':avg([by[q,'top40']['all_evidence'] for q in ids]),
            'top40_mean_fact_recall':avg([by[q,'top40']['fact_recall'] for q in ids]),
            'all_primary_correct':sum(all(by[q,m]['em']==1 for m in MAIN) for q in ids),
            'all_primary_wrong':sum(all(by[q,m]['em']==0 for m in MAIN) for q in ids),
            'primary_correct_count_hist':dict(Counter(sum(int(by[q,m]['em']) for m in MAIN) for q in ids)),
            'unique_retrieved_articles':len(set().union(*title_sets))}
        if name not in ['최초24','누적24']:
            old_articles={d['doc_id'] for q in sample['retained_previous24'] for d in retrieval[q]['top40']}
            features[name]['queries_with_top40_article_overlap_first24']=sum(bool(s&old_articles) for s in title_sets)
    changes={}
    for name in cohorts:
        if name=='최초24':continue
        ids=cohorts[name];orig=cohorts['최초24'];changes[name]={}
        for m in methods:
            a=np.array([by[q,m]['em'] for q in ids]);b=np.array([by[q,m]['em'] for q in orig]);delta=a[boot_indices[name]].mean(axis=1)-b[boot_indices['최초24']].mean(axis=1)
            # Difference in the method-vs-Top20 gap across independent question cohorts.
            ag=a-np.array([by[q,'top20']['em'] for q in ids]);bg=b-np.array([by[q,'top20']['em'] for q in orig]);drift=ag[boot_indices[name]].mean(axis=1)-bg[boot_indices['최초24']].mean(axis=1)
            changes[name][m]={'em_difference':float(a.mean()-b.mean()),'ci95':np.percentile(delta,[2.5,97.5]).tolist(),
                'vs_top20_gap_change':float(ag.mean()-bg.mean()),'gap_change_ci95':np.percentile(drift,[2.5,97.5]).tolist()}
    pairs={}
    for name,ids in cohorts.items():
        pairs[name]={}
        for m in ['car_raw','taak_wide','recomp_dedup5746','long_reduced50']:
            wins=[q for q in ids if by[q,m]['em']>by[q,'top20']['em']];losses=[q for q in ids if by[q,m]['em']<by[q,'top20']['em']]
            pairs[name][m]={'wins':wins,'losses':losses,'win_types':dict(Counter(retrieval[q]['question_type'] for q in wins)),'loss_types':dict(Counter(retrieval[q]['question_type'] for q in losses))}
    save(OUT/'analysis.json',{'new100_complete':new_complete,'summaries':summaries,'features':features,'changes_vs_first24':changes,'paired_vs_top20':pairs,
        'sampling':sample,'limits':['Independent-cohort stratified bootstrap; does not account for shared article/topic dependence.','No intrinsic difficulty labels. Observed performance and retrieval coverage are descriptive proxies.','Original100 reused; new100 freshly generated in a separate session.','No partial new100 outcome reporting.']})
    sections=[]
    sections.append('<h2>서로 겹치지 않는 질문 집단</h2>'+table(['방법']+list(cohorts),[[LABELS.get(m,m)]+[f"{summaries[n][m]['correct']}/{len(ids)} · {summaries[n][m]['em']*100:.2f}%" for n,ids in cohorts.items()] for m in methods]))
    sections.append('<h2>누적 평가</h2>'+table(['방법']+list(cum),[[LABELS.get(m,m)]+[f"{summaries[n][m]['correct']}/{len(ids)} · {summaries[n][m]['em']*100:.2f}%" for n,ids in cum.items()] for m in methods]))
    sections.append('<h2>질문 집단의 검색·근거 특성</h2>'+table(['집단','질문 수','평균 지정 근거 수','Top-20 모든 근거','Top-40 모든 근거','Top-40 평균 근거 보존','9설정 모두 정답','9설정 모두 오답'],[[n,f['n'],f"{f['mean_gold_facts']:.2f}",f"{f['top20_all_gold']*100:.2f}%",f"{f['top40_all_gold']*100:.2f}%",f"{f['top40_mean_fact_recall']*100:.2f}%",f['all_primary_correct'],f['all_primary_wrong']] for n,f in features.items() if n in cohorts]))
    sections.append('<p>9설정은 Top-5·10·18·20·40, CAR, TAA-k, RECOMP, LongLLMLingua다. 지정 근거 수는 추론 단계 수가 아니다. 공통 정답·오답은 현재 모델과 입력 조건에서의 관찰이며 질문 고유의 난이도 판정은 아니다.</p>')
    type_rows=[]
    for m in MAIN:
        for t in types:
            type_rows.append([LABELS[m],t.replace('_query','')]+[f"{summaries[n][m]['by_type'][t]['em']*100:.2f}% (n={summaries[n][m]['by_type'][t]['n']})" for n in cohorts])
    sections.append('<h2>질문 유형별 정답률</h2>'+table(['방법','유형']+list(cohorts),type_rows))
    sections.append('<h2>상승 폭과 방법 간 차이의 불확실성</h2><p>최초 24개와 각 추가 집단을 비교한다. 각 집단 안에서 질문 유형별로 재추출한 bootstrap 10,000회 결과다. 기사·주제를 공유하는 질문의 의존성과 생성 반복 변동은 반영하지 못한다. 구간이 0을 포함하면 상승이나 상대적 이점의 변화를 확정하기 어렵다.</p>'+table(['추가 집단','방법','EM 차이 [95% 구간] %p','Top-20 대비 격차 변화 [95% 구간] %p'],[[n,LABELS.get(m,m),f"{v['em_difference']*100:+.2f} [{v['ci95'][0]*100:+.2f}, {v['ci95'][1]*100:+.2f}]",f"{v['vs_top20_gap_change']*100:+.2f} [{v['gap_change_ci95'][0]*100:+.2f}, {v['gap_change_ci95'][1]*100:+.2f}]"] for n,ms in changes.items() for m,v in ms.items()]))
    # Keep same-session time comparisons separate, with matched exclusions.
    tr=[]
    for label,exp in [('기존100',OLD)]+([('신규100',H)] if new_complete else []):
        s=json.loads((exp/'results/summary.json').read_text())
        for m in s['methods']:
            x=s['methods'][m];tm=s['timing_common'][m]
            tr.append([label,LABELS.get(m,m),f"{x['input_tokens']['mean']:.1f}",f"{x['all_gold_questions']}/100",f"{x['fact_recall']['mean']*100:.2f}%",f"{tm['selector_seconds']['mean']:.4f}/{tm['selector_seconds']['p95']:.4f}",f"{tm['measured_sum_seconds']['mean']:.2f}/{tm['measured_sum_seconds']['p95']:.2f}",tm['n']])
    sections.append('<h2>실행 집단별 품질·비용</h2><p>시간은 동일 실행 집단 안에서 비교한다. 선택 시간 및 별도 측정한 온라인 입력 준비+생성 시간의 평균/p95를 표시했다. 최초 검색·오프라인 문장 벡터화는 포함하지 않는다. 기존100과 신규100의 실행 시점 차이를 기법 개선 효과로 해석하지 않는다. 전체 고정 k 경향과 실제 토큰 인접 비교는 각 실행의 fixed_trend.json 및 summary.json에 보존한다.</p>'+table(['실행','방법','평균 입력','모든 근거','평균 근거','선택 평균/p95 초','준비+생성 평균/p95 초','시간 n'],tr))
    # Standard plotting tool, embedded image for offline single-file delivery.
    os.environ.setdefault('MPLCONFIGDIR',str(H/'results/mplconfig'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(12,5));x=np.arange(len(MAIN));width=.8/len(cohorts)
    for i,n in enumerate(cohorts):
        vals=[summaries[n][m]['em']*100 for m in MAIN]
        ax.bar(x-.4+width/2+i*width,vals,width,label={'최초24':'Original 24','추가76':'Added 76','신규100':'New 100'}[n])
    ax.set_xticks(x,[LABELS[m] for m in MAIN],rotation=25,ha='right');ax.set_ylabel('Exact match (%)');ax.set_ylim(0,100);ax.legend();ax.grid(axis='y',alpha=.2);fig.tight_layout();buf=io.BytesIO();fig.savefig(buf,format='png',dpi=160);plt.close(fig)
    (OUT/'cohorts.png').write_bytes(buf.getvalue());img=base64.b64encode(buf.getvalue()).decode()
    status='신규 100질문까지 완료한 200질문 분석' if new_complete else '기존 100질문 분석 · 신규 100질문 평가 대기/진행 중'
    body=f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>질문 확대에 따른 결과 분석</title><style>body{{background:#172126;color:#f5f7f4;font:17px/1.8 Arial,sans-serif;max-width:1250px;margin:auto;padding:36px}}h1,h2,a{{color:#65dcc0}}p{{color:#c1cdd2}}table{{border-collapse:collapse;width:100%}}td,th{{padding:10px;border-bottom:1px solid #42555f;text-align:left}}.scroll{{overflow:auto}}img{{max-width:100%}}</style></head><body><h1>질문 확대에 따른 결과 분석</h1><p>{status}</p>
    <p>최초24·추가76·신규100은 서로 겹치지 않는 집단이다. 누적100·200은 이전 집단을 포함한다. 추가 질문은 고정 seed로 유형별 추출했으며 개발4질문은 제외했다. 기법 설정을 바꾸지 않았으므로 집단 간 정답률 변화는 기법 자체의 개선이 아니다.</p>
    <img alt="서로 다른 질문 집단의 방법별 정답률" src="data:image/png;base64,{img}">{''.join(sections)}
    <h2>해석 범위</h2><p>근거 포함이 높은 집단에서 정답률도 높다면 검색 조건이 설명 후보가 된다. 이를 인과관계로 확정하지 않는다. 질문 유형 안에서도 주제·정답 형식·필요한 관계가 다르며, 기존24가 작아 표본 변동이 크다. 균형 추출 결과는 전체 데이터셋의 자연 분포 성능과 다르다.</p><p>CAR는 논문 기반 독립 구현, TAA-k는 공식 선택 코드의 검사 범위 확대, RECOMP는 공식 추출 모델과 로컬 중복 제거·선택, LongLLMLingua는 공식 알고리즘의 GPT-2 CPU 적용 설정이다. Adaptive-RAG와 추가 검색은 이번 평가에 포함하지 않는다.</p></body></html>'''
    (OUT/'index.html').write_text(body)
    print(json.dumps({'new100_complete':new_complete,'cohorts':{n:len(v) for n,v in cohorts.items()},'features':{n:f for n,f in features.items() if n in cohorts},'report':str(OUT/'index.html')},ensure_ascii=False))

if __name__=='__main__': main()
