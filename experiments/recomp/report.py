"""Generate a self-contained Korean comparison report from measured artifacts."""
import json,csv,html,statistics,collections
from common import *
E=lambda s:html.escape(str(s))
out=ROOT/'results';summary=json.loads((out/'summary.json').read_text());base=json.loads((ROOT.parent/'taak/results/full/summary.json').read_text());latency=json.loads((out/'latency.json').read_text())
rows=list(csv.DictReader((out/'per_query.csv').open()));old=list(csv.DictReader((ROOT.parent/'taak/results/full/per_query.csv').open()))
lookup={(int(r['query_id']),r['method']):r for r in rows+old};details=readlines(out/'details.jsonl');sentences=readlines(ROOT/'cache/sentences.jsonl')
qs={q['query_id']:q for q in readlines(CAR/'results/multihop_top40/retrievals.jsonl')}
n=summary['n'];methods={**base['methods'],**summary['methods']};labels=dict(top16='Top-16',top20='Top-20',top40='Top-40',car_raw='CAR',taak_official='TAA-k',recomp_s2='RECOMP · 2문장',recomp_s4='RECOMP · 4문장',recomp_s8='RECOMP · 8문장',recomp_s16='RECOMP · 16문장',recomp_budget2905='RECOMP · ≤2,905토큰',recomp_budget5746='RECOMP · ≤5,746토큰')
order=list(labels)
pairs={}
for r,b in [('recomp_budget2905','taak_official'),('recomp_budget5746','car_raw')]:
 diffs=[(int(lookup[d['query_id'],r]['all_evidence']),int(lookup[d['query_id'],b]['all_evidence'])) for d in details]
 pairs[r]=dict(baseline=b,wins=sum(x>y for x,y in diffs),losses=sum(x<y for x,y in diffs),ties=sum(x==y for x,y in diffs),all_evidence_percentage_point_delta=(methods[r]['all_evidence']-methods[b]['all_evidence'])*100)
types={}
for qt in sorted({r['question_type'] for r in rows}):
 types[qt]={}
 for m in order:
  rr=[r for r in rows+old if r['method']==m and r['question_type']==qt]
  types[qt][m]=dict(n=len(rr),all_evidence=statistics.mean(float(r['all_evidence']) for r in rr),fact_recall=statistics.mean(float(r['fact_recall']) for r in rr))
gold_sources=dict(collections.Counter(len({e['title'] for e in d['evidence']}) for d in details))
more_than_two=sum(len({e['title'] for e in d['evidence']})>2 for d in details)
analysis=dict(gold_source_count_distribution=gold_sources,queries_requiring_more_than_two_sources=more_than_two,comparisons=pairs,by_question_type=types,note='fixed global prompt budgets approximate baseline mean; not per-question token matching or an original RECOMP setting')
(out/'analysis.json').write_text(json.dumps(analysis,indent=2))
# Deterministic examples: first eligible success, duplicate failure, matched-budget win/loss, retrieval failure.
criteria=[('2문장으로 모든 근거 보존',lambda d:d['methods']['recomp_s2']['all_evidence']),('같은 문장이 두 자리를 차지',lambda d:d['methods']['recomp_s2']['unique_texts']<2 and all(d['top40_kept']) and not d['methods']['recomp_s2']['all_evidence']),('비슷한 토큰 예산에서 CAR보다 근거 보존',lambda d:int(lookup[d['query_id'],'recomp_budget5746']['all_evidence'])>int(lookup[d['query_id'],'car_raw']['all_evidence'])),('비슷한 토큰 예산에서도 CAR보다 근거 손실',lambda d:int(lookup[d['query_id'],'recomp_budget5746']['all_evidence'])<int(lookup[d['query_id'],'car_raw']['all_evidence'])),('Top-40부터 근거가 누락된 질문',lambda d:not all(d['top40_kept']))]
examples=[]
for title,fn in criteria:
 d=next((d for d in details if fn(d)),None)
 if d:examples.append(dict(label=title,**d))
(out/'examples.json').write_text(json.dumps(examples,ensure_ascii=False,indent=2))

def table(headers,rs):return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in r)+'</tr>' for r in rs)+'</tbody></table></div>'
def pct(x):return f'{x*100:.2f}%'
results=[]
for key in order:
 m=methods[key];unit=f"{m['sentences']:.1f}문장" if key.startswith('recomp') else f"{m['chunks']:.1f}청크"
 results.append([labels[key],unit,f"{m['prompt_tokens']:,.0f}",pct(1-m['prompt_tokens']/methods['top40']['prompt_tokens']),pct(m['fact_recall']),f"<b>{pct(m['all_evidence'])}</b> ({m['all_evidence_count']:,}/{n:,})"])
res_table=table(['방법','평균 선택량','프롬프트 토큰','Top-40 대비 절감','근거 평균 보존율','모든 근거 보존 질문'],results)
points=''
colors=['#b9c3ca','#b9c3ca','#f3f5f5','#ffab70','#ffd56a','#7ae2ca','#63cbb5','#50b4a1','#3c9d8d','#a0baff','#cfabff']
for i,key in enumerate(order):
 m=methods[key];x=70+m['prompt_tokens']/12000*650;y=340-m['all_evidence']/.45*285
 points+=f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{colors[i]}"><title>{E(labels[key])}: {m["prompt_tokens"]:.0f}토큰 / {pct(m["all_evidence"])}</title></circle>'
svg=f'<svg viewBox="0 0 910 400" role="img" aria-label="토큰과 모든 근거 보존율 비교"><path d="M70 35V340H770" stroke="#66777f" fill="none"/><text x="70" y="20" fill="#bdcad0">모든 근거 보존율 (위일수록 높음)</text><text x="540" y="389" fill="#bdcad0">프롬프트 토큰 →</text>'+''.join(f'<text x="16" y="{340-v/.45*285+5}" fill="#bdcad0">{v*100:.0f}%</text><path d="M70 {340-v/.45*285}H770" stroke="#33464e"/>' for v in [0,.1,.2,.3,.4])+''.join(f'<text x="{70+t/12000*650-14}" y="365" fill="#bdcad0">{t:,}</text>' for t in [0,3000,6000,9000,12000])+points+'</svg><div class=legend>'+''.join(f'<span style="color:{colors[i]}">● {E(labels[k])}</span>' for i,k in enumerate(order))+'</div>'
manifest=summary['manifest'];s2=methods['recomp_s2'];b5746=methods['recomp_budget5746'];diff=pairs['recomp_budget5746']['all_evidence_percentage_point_delta']
content=f'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RECOMP · CAR · TAA-k 비교 분석</title><style>
:root{{--bg:#172126;--panel:#202e35;--text:#f5f7f4;--muted:#b7c5cc;--mint:#65dcc0;--orange:#ffa567}}*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font-family:Arial,"Apple SD Gothic Neo",sans-serif;line-height:1.7}}main{{max-width:1190px;margin:auto;padding:44px 32px 90px}}h1{{font-size:clamp(30px,4vw,50px);line-height:1.23}}h2{{margin:0 0 18px;font-size:27px;line-height:1.4}}h3{{color:var(--mint)}}section{{padding:32px 0;border-top:1px solid #3b4b53}}p{{color:var(--muted)}}a{{color:var(--mint)}}.tag{{color:var(--mint);font-weight:bold;letter-spacing:.1em}}.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin:24px 0}}.card,.callout{{background:var(--panel);padding:23px;border-radius:12px}}.big{{font-size:35px;color:var(--mint);font-weight:bold}}.orange{{color:var(--orange)}}.legend{{display:flex;flex-wrap:wrap;gap:10px 24px;font-size:13px}}.scroll{{overflow:auto}}table{{border-collapse:collapse;width:100%;font-size:14px;white-space:nowrap}}td,th{{padding:13px 15px;border-bottom:1px solid #3b4b53;text-align:left}}th{{color:var(--mint);background:var(--panel)}}svg{{width:100%;height:auto}}details{{padding:15px 18px;margin:12px 0;background:var(--panel);border-radius:9px}}summary{{cursor:pointer;font-weight:bold}}blockquote{{border-left:3px solid var(--mint);padding-left:16px;margin:14px 0;color:var(--muted);overflow-wrap:anywhere}}code{{color:var(--orange)}}li{{margin:9px 0}}.small{{font-size:13px}}@media(max-width:700px){{main{{padding:25px 18px}}.cards{{grid-template-columns:1fr}}h2{{font-size:23px}}}}
</style><main><div class="tag">2026.10.07 · MultiHop-RAG · 동일 Top-40 · {n:,}질문</div><h1>RECOMP는 문장을 남깁니다.<br>얼마나 줄이고, 어떤 근거를 잃었을까?</h1><p>공식 HotpotQA 추출형 모델의 전이 적용 실험. CAR·TAA-k와 질문·검색 후보를 고정하고, 문장 선택 후의 근거 보존과 토큰·시간을 비교했습니다.</p>
<div class="cards"><div class="card">논문 HotpotQA 설정 · 2문장<div class="big">{s2['prompt_tokens']:,.0f} 토큰</div>모든 근거 보존 {pct(s2['all_evidence'])}</div><div class="card">추가 설정 · ≤5,746토큰<div class="big">{pct(b5746['all_evidence'])}</div>CAR 대비 {diff:+.2f}%p · 평균 {b5746['prompt_tokens']:,.0f}토큰</div><div class="card">검색 Top-40의 상한<div class="big">869 / 2,189</div>나머지 1,320질문은 선택 이전부터 근거 누락</div></div>
<p class="orange">이 수치는 답변 정확도가 아닙니다. LLM 답변 생성·EM/F1은 측정하지 않았으며, 원 논문의 결과를 재현했다는 의미도 아닙니다.</p>
<section><h2>1. 구현한 RECOMP의 범위</h2><p>RECOMP 논문은 검색 결과를 압축해 언어 모델의 입력을 줄입니다. 이번에는 저자가 공개한 <b>추출형 모델</b>을 사용했습니다. 질문과 후보 문장을 각각 인코딩하고, 질문–문장 벡터의 내적이 높은 문장부터 선택합니다. 원문을 새로 쓰는 추상형, 모델 재학습, 답변 생성은 포함하지 않았습니다.</p>
<div class="callout"><b>Top-40 청크 → 문장 분리 → 공식 BERT 계열 압축 모델 → 내적 순위 → 상위 문장 선택</b><p><code>score(q, s) = mean_pool(Encoder(q)) · mean_pool(Encoder(s))</code><br>PAD를 제외한 평균 풀링, L2 정규화 없음. 공식 함수와 분리 인코딩 점수 일치 검증 완료.</p></div>
<p>논문은 출력 언어 모델에 유용한 문장을 구별하도록 추출형 압축기를 학습합니다. 따라서 단순히 검색 상위 청크를 잘라내는 CAR·TAA-k와 달리, 별도의 학습된 신경망으로 청크 안의 문장까지 선택합니다. <a href="https://arxiv.org/abs/2310.04408">논문</a> · <a href="https://github.com/carriex/recomp">공식 구현</a></p>
</section><section><h2>2. 비교 조건과 지표</h2>{table(['구분','이번 실험'],[['질문·후보','기존 CAR/TAA-k와 동일한 2,189질문 × Top-40'],['검색 환경','MiniLM cosine · 256토큰 청크 · 32토큰 중복'],['주 설정','공식 HotpotQA 모델 + 상위 2문장'],['민감도 비교','4·8·16문장; 선택 개수는 결과 확인 전에 고정'],['예산 비교','≤2,905 / ≤5,746 프롬프트 토큰: 기존 TAA-k/CAR 평균 근사'],['프롬프트','공통 지시문·질문 포함; 선택 문장마다 Document 번호·제목, o200k_base 추정'],['근거 보존','같은 출처의 gold fact 텍스트가 선택 후 실제 남았는지 확인'],['데이터 상한 검증','전체 문장 보존 시 기존 Top-40 근거 지표와 전 질문 일치']])}<p>예산 비교는 이번 프로젝트에서 추가한 설정입니다. 동일한 문장 순위의 앞부분을 예산에 맞게 남기며, 비싼 문장을 건너뛰거나 정답을 보고 개수를 조정하지 않습니다. 전역 예산이 기존 방법의 <b>평균</b>에 가까울 뿐 질문별 토큰을 정확히 맞춘 비교는 아닙니다.</p><p>모든 근거 보존율 = 모든 gold fact가 남은 질문 비율. 근거 평균 보존율 = 질문별 보존한 fact 비율의 평균. 공백·문장부호를 정규화한 원문 일치 기준이므로 의미적으로 동등한 대체 근거까지 판정하지 않습니다. 정답 이름을 직접 알려주는 다른 문장을 남겨도 지정된 gold fact가 없으면 실패로 집계되므로, 낮은 근거 보존율을 곧바로 낮은 답변 정확도로 해석할 수 없습니다.</p></section>
<section><h2>3. 전수 비교 결과</h2>{res_table}<p>문서 선택 단위는 256토큰 청크, RECOMP 선택 단위는 문장입니다. 선택 개수 자체보다 입력 토큰과 근거 보존을 함께 비교해야 합니다. 중복 청크에서 나온 동일 문장은 원래대로 유지했으며, 이번 실험에서 중복 제거 개선을 추가하지 않았습니다.</p>{svg}</section>
<section><h2>4. 비슷한 토큰 예산에서의 비교</h2>{table(['비교','모든 근거 보존율 차이','RECOMP만 보존','기존 방법만 보존','둘의 결과 같음'],[[f"{labels[k]} vs {labels[v['baseline']]}",f"{v['all_evidence_percentage_point_delta']:+.2f}%p",v['wins'],v['losses'],v['ties']] for k,v in pairs.items()])}<p>2문장 설정의 큰 절감률만으로 CAR·TAA-k보다 우수하다고 판단할 수 없습니다. 더 많은 문장을 허용했을 때 근거 손실을 얼마나 회복하는지, 비슷한 비용에서 무엇을 남기는지가 핵심입니다. 단일 코퍼스·검색기·학습 모델의 결과이며 일반적 우열이나 통계적 유의성을 주장하지 않습니다.</p></section>
<section><h2>5. 시간: 미리 계산한 문장 벡터의 비용도 포함해 해석</h2>
<p>이번 전체 후보의 {manifest['sentence_occurrences']:,}개 문장 위치에 대해 중복 텍스트를 공유하여 {manifest['unique_sentence_texts']:,}개 벡터를 계산했습니다. <b>오프라인 문장 인코딩 {manifest['offline_sentence_encoding_seconds']/60:.1f}분</b>, 모델 로딩 {manifest['model_load_seconds']:.1f}초. 이는 질문별 온라인 시간에 숨겨 넣지 않고 별도로 보고합니다.</p>
{table(['16질문 고정 표본 · 같은 프로세스','평균','P95'],[[dict(car_ms='CAR 선택',taak_ms='TAA-k 선택',recomp_cached_ms='RECOMP · 문장 벡터 캐시 있음',recomp_uncached_ms='RECOMP · 문장 벡터 캐시 없음')[k],f"{v['mean']:,.1f} ms",f"{v['p95']:,.1f} ms"] for k,v in latency['summary'].items()])}
<p>로컬 CPU, Torch 4스레드 / BLAS 1스레드. 모델은 메모리에 올린 상태입니다. 캐시 없음은 질문과 모든 후보 문장을 인코딩하는 비용을 포함합니다. 표본 seed=20261006, 16질문에 각 1회, 입력은 동일합니다. 검색·LLM 생성·모델 로딩·예산 패킹은 위 표에서 제외했습니다.</p><p>전체 {n:,}질문에서 캐시 사용 시 질문 인코딩·점수 계산·정렬 평균 {s2['rank_ms']:.1f}ms; ≤5,746토큰 예산 패킹은 별도 평균 {b5746['packing_ms']:.1f}ms. 반복 부하 실험이나 실제 서비스 응답 시간은 아닙니다.</p></section>
<section><h2>6. 질문별 선택과 실패 사례</h2><p>고정 문장 설정의 선택량은 설계상 동일합니다. 예산 설정에서 선택 문장 수가 달라지는 이유는 질문과 문장의 길이가 다르기 때문이며, CAR의 군집 경계나 TAA-k의 통계적 절단점을 적용한 결과가 아닙니다.</p>'''
content+=table(['방법','평균 문장 수','최소 / 최대','동일 문장 중복 선택 질문'],[[labels[k],f"{methods[k]['sentences']:.1f}",f"{min(map(int,methods[k]['sentence_histogram']))} / {max(map(int,methods[k]['sentence_histogram']))}",f"{methods[k]['duplicate_sentence_questions']:,} / {n:,}"] for k in order if k.startswith('recomp')])
for ex in examples:
 content+=f'<details><summary>{E(ex["label"])} · 질문 #{ex["query_id"]}</summary><p>{E(ex["question"])}</p><p>데이터셋 정답: {E(ex["answer"])} · 종류: {E(ex["question_type"])}</p><h3>RECOMP가 상위 2개로 선택한 문장</h3>'
 for sid in ex['methods']['recomp_s2']['sids']:
  s=sentences[sid];content+=f'<blockquote><b>{E(s["title"])}</b><br>{E(s["text"])}</blockquote>'
 content+=table(['Gold fact','Top-40','RECOMP 2문장','RECOMP ≤5,746'],[[E(ev['fact']),('보존' if ex['top40_kept'][i] else '누락'),('보존' if ex['methods']['recomp_s2']['kept'][i] else '누락'),('보존' if ex['methods']['recomp_budget5746']['kept'][i] else '누락')] for i,ev in enumerate(ex['evidence'])])+'</details>'
content+=f'''<p><b>{more_than_two:,}/{n:,}질문은 gold 근거 출처가 3개 이상</b>입니다. 문장 2개는 최대 두 출처만 담을 수 있으므로, 이 질문들은 선택 점수가 완벽해도 모든 지정 근거를 보존할 수 없습니다. HotpotQA의 2문장 설정을 다른 데이터셋에 그대로 옮긴 구조적 제한입니다.</p><p>기존 256토큰 청크를 먼저 고정하고 그 안에서 분리했기 때문에 청크 양끝의 문장 조각도 후보에 포함됩니다. 이는 원 논문 환경과의 차이이며 별도 개선은 적용하지 않았습니다.</p><p>2문장 설정에서 동일 문장이 두 자리를 차지한 질문은 {s2['duplicate_sentence_questions']:,}개입니다. 중복 선택, 다중 근거를 담기 어려운 짧은 출력, 검색 단계의 누락을 구분해야 합니다. HotpotQA에서 학습한 모델의 도메인 전이가 영향을 줄 가능성도 있지만, 이번 실험만으로 원인별 기여도를 확정할 수 없습니다.</p></section>
<section><h2>7. 원 논문과 이번 실험의 차이</h2>{table(['항목','RECOMP 논문 v1 · HotpotQA','이번 적용 실험'],[['데이터','HotpotQA dev 500개 표본','MultiHop-RAG 매핑 가능 질문 2,189개'],['입력','Wikipedia 기반 Top-5 검색 문서','기존 MiniLM Top-40 뉴스 청크'],['출력','추출형 2문장','2문장 + 개수/토큰 예산 민감도 비교'],['답변 모델','Flan-UL2 20B','생성하지 않음'],['측정','답변 EM/F1, 근거 문서 토큰','gold fact 보존, 공통 프롬프트 토큰, 시간']])}<p>논문 토큰 표는 in-context 예시를 제외한 근거 텍스트 기준이므로, 이번의 지시문·질문·제목을 포함한 프롬프트 수치와 직접 비교하지 않습니다. 논문의 “selective augmentation”을 이번 추출형이 자동으로 빈 문맥을 선택했다는 의미로 설명해서도 안 됩니다. <a href="https://arxiv.org/pdf/2310.04408v1">논문 v1 §4.2·Table 2·§6</a></p></section>
<section><h2>8. 프로젝트에 적용할 부분과 남은 검증</h2><ul><li><b>CAR·TAA-k:</b> 기존 검색 점수로 청크의 절단 위치를 선택하는 비교 기준선.</li><li><b>RECOMP:</b> 청크 내부에서도 질문과 관련된 문장을 골라 토큰을 줄이는 구성 요소.</li><li><b>추후 후보:</b> 문장 중복 제거, 출처 다양성 확보, 토큰 예산 조절, 청크 선택과 문장 압축의 결합. 이번에는 구현하지 않았습니다.</li><li><b>판단에 필요한 다음 검증:</b> 답변 EM/F1·실제 API 토큰·전체 지연을 측정해, 근거 보존 차이가 답변 품질 차이로 이어지는지 확인.</li></ul><p>개선·조합 실험은 시작하지 않았습니다. 이번 산출물은 세 방법의 구현 차이와 동일 후보 기반 비교를 판단하는 자료입니다.</p></section>
<section><h2>9. 재현 자료와 출처</h2><ul><li><a href="https://arxiv.org/abs/2310.04408">RECOMP: Improving Retrieval-Augmented LMs with Compression and Selective Augmentation</a></li><li><a href="https://github.com/carriex/recomp/tree/51d4432151efb3275257a9407dc71d1e5ec6634d">공식 코드 · 고정 커밋</a></li><li><a href="https://huggingface.co/fangyuan/hotpotqa_extractive_compressor/tree/25d11ad98ac802590c903af50d8735049679e8ef">사용 모델 · 고정 revision</a></li><li><a href="https://github.com/yixuantt/MultiHop-RAG">MultiHop-RAG 데이터셋</a></li><li><a href="per_query.csv">전수 결과 CSV</a> · <a href="summary.json">집계 JSON</a> · <a href="analysis.json">유형·승패 분석</a> · <a href="latency.json">시간 측정 원자료</a> · <a href="examples.json">사례 원자료</a></li></ul><p class="small">모델: CPU · 외부 LLM API 호출 없음 · GPU 대여 없음. 추출형 구현 및 선택 단계 분석까지만 완료.</p></section></main></html>'''
(out/'RECOMP_CAR_TAAk_비교분석.html').write_text(content)
print(json.dumps(dict(methods={k:{f:v[f] for f in ['prompt_tokens','all_evidence','fact_recall','all_evidence_count']} for k,v in summary['methods'].items()},comparisons=pairs),indent=2))
