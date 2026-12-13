"""Audience-facing progress/result report built only from recorded outcomes."""
from common import *
from html import escape as esc
from collections import Counter
DEST=R/'output/2026-11-18/RECOMP정보별선택'
NAMES={'A':'A · 기존 RECOMP','B':'B · 정보별 점수','C':'C · 선택 편중 완화'}
def name(m):return NAMES.get(m,m.replace('top','고정 Top-'))
def table(headers,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(str(x))+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def stats(rows):
    result={}
    for m in sorted({x['method'] for x in rows}):
        rr=[x for x in rows if x['method']==m]
        result[m]=dict(n=len(rr),correct=sum(x['em'] for x in rr),em=float(np.mean([x['em'] for x in rr])),f1=float(np.mean([x['f1'] for x in rr])),
          tokens=float(np.mean([x['expected_prompt_tokens'] for x in rr])),all_gold=float(np.mean([x['all_evidence'] for x in rr])),fact_recall=float(np.mean([x['fact_recall'] for x in rr])),
          underfill=float(np.mean([x.get('token_cap',x['expected_prompt_tokens'])-x['expected_prompt_tokens'] for x in rr])),
          preprocess_mean=float(np.mean([x['preprocessing']['online_seconds'] for x in rr])),preprocess_p95=float(np.percentile([x['preprocessing']['online_seconds'] for x in rr],95)),
          selector_mean=float(np.mean([x['preprocessing']['selection_seconds'] for x in rr])),selector_p95=float(np.percentile([x['preprocessing']['selection_seconds'] for x in rr],95)),
          sum_mean=float(np.mean([x['measured_sum_seconds'] for x in rr])),sum_p95=float(np.percentile([x['measured_sum_seconds'] for x in rr],95)),
          truncated=sum(x['output_truncated'] for x in rr))
    return result
def paired(rows,m):
    a={x['query_id']:x for x in rows if x['method']=='A'};b={x['query_id']:x for x in rows if x['method']==m}
    ids=sorted(a);assert set(ids)==set(b)
    dif=np.array([b[i]['em']-a[i]['em'] for i in ids]);types=[a[i]['question_type'] for i in ids]
    rng=np.random.default_rng(20261118);samples=np.zeros(10000)
    for typ in sorted(set(types)):
        ii=np.array([j for j,t in enumerate(types) if t==typ]);draw=rng.choice(ii,size=(10000,len(ii)),replace=True);samples+=dif[draw].sum(axis=1)
    samples/=len(ids)
    return dict(diff_pp=float(dif.mean()*100),ci95_pp=(np.percentile(samples,[2.5,97.5])*100).tolist(),
      wins=[ids[j] for j,v in enumerate(dif) if v>0],losses=[ids[j] for j,v in enumerate(dif) if v<0],
      prediction_changes=sum(a[i]['prediction']!=b[i]['prediction'] for i in ids),same_prompt=sum(a[i]['prompt_sha256']==b[i]['prompt_sha256'] for i in ids))
def block(split):
    path=O/f'{split}_logical.json'
    if not path.exists():return '<p>답변 평가 미완료. 완료된 결과를 집계한 뒤 가설을 판정한다.</p>',None
    rows=read(path);s=stats(rows);pairs={m:paired(rows,m) for m in ['B','C'] if m in s}
    html=table(['방법','정답 / 질문','EM / F1 (%)','입력 토큰','모든 근거 / 평균 근거 보존 (%)'],[
      [esc(name(m)),f'{int(v["correct"])}/{v["n"]}',f'{v["em"]*100:.2f} / {v["f1"]*100:.2f}',f'{v["tokens"]:,.2f}',f'{v["all_gold"]*100:.2f} / {v["fact_recall"]*100:.2f}'] for m,v in s.items()])
    html+=table(['방법','전처리 평균 / p95 (초)','선택만 평균 / p95 (초)','전처리+생성 평균 / p95 (초)','A 예산 대비 미사용 토큰'],[
      [esc(name(m)),f'{v["preprocess_mean"]:.4f} / {v["preprocess_p95"]:.4f}',f'{v["selector_mean"]:.5f} / {v["selector_p95"]:.5f}',f'{v["sum_mean"]:.3f} / {v["sum_p95"]:.3f}',f'{v["underfill"]:.2f}'] for m,v in s.items()])
    for m,p in pairs.items():
        ci=p['ci95_pp'];html+=f'<p><b>{esc(name(m))} − A:</b> EM {p["diff_pp"]:+.2f}%p, 유형별 대응 bootstrap 95% 구간 [{ci[0]:+.2f}, {ci[1]:+.2f}]%p. 개선 {len(p["wins"])}질문, 악화 {len(p["losses"])}질문. 동일 입력 {p["same_prompt"]}질문.</p>'
    types=sorted({x['question_type'] for x in rows})
    html+='<h3>질문 유형별 EM</h3>'+table(['방법']+types,[[esc(name(m))]+[f'{sum(x["em"] for x in rows if x["method"]==m and x["question_type"]==t):.0f}/{sum(x["method"]==m and x["question_type"]==t for x in rows)}' for t in types] for m in s])
    if split=='test':
        top=s['top40'];html+='<h3>입력 절감과 근거 손실</h3>'+table(['방법','Top-40 대비 토큰 절감','모든 근거 보존 차이 (%p)','EM 차이 (%p)'],[
          [esc(name(m)),f'{100*(1-v["tokens"]/top["tokens"]):.2f}%',f'{100*(v["all_gold"]-top["all_gold"]):+.2f}',f'{100*(v["em"]-top["em"]):+.2f}'] for m,v in s.items()])
        html+='<p>비슷한 입력량의 고정 기준선은 최종 선택 결과의 실제 토큰 평균을 위·아래에서 감싸는 k로 정했다. 문장 수를 문서 조각 수와 같은 단위로 취급하지 않았다.</p>'
        trend=lines(O/'test_fixed_trend.jsonl');pts=[]
        for k in range(1,41):
            rr=[r for r in trend if r['method']==f'top{k}'];pts.append((float(np.mean([r['expected_prompt_tokens'] for r in rr])),float(np.mean([r['all_evidence'] for r in rr]))))
        xmax=max(x for x,y in pts)*1.05;xy=lambda x,y:(55+650*x/xmax,275-230*y)
        coords=' '.join(f'{xy(x,y)[0]:.1f},{xy(x,y)[1]:.1f}' for x,y in pts)
        svg=f'<svg viewBox="0 0 760 330" role="img" aria-label="고정 Top-1~40의 입력 토큰과 지정 근거 보존"><path d="M55 40V275H730" fill="none" stroke="#899"/><polyline points="{coords}" fill="none" stroke="#9caeb5" stroke-width="2"/>'
        for k in [5,10,20,40]:
            x,y=xy(*pts[k-1]);svg+=f'<text x="{x}" y="{y-10}" fill="#c9d3d6" font-size="12">Top-{k}</text>'
        for m in ['A','B','C']:
            if m in s:
                x,y=xy(s[m]['tokens'],s[m]['all_gold']);svg+=f'<circle cx="{x}" cy="{y}" r="5" fill="{"#ffb074" if m!="A" else "#60d9c2"}"/><text x="{x+8}" y="{y+15}" fill="white">{m}</text>'
        svg+='<text x="280" y="315" fill="white">평균 입력 토큰 →</text><text x="55" y="25" fill="white">모든 지정 근거 보존 비율 ↑</text></svg>'
        html+=svg+'<p>곡선은 고정 Top-1~40의 근거 보존이며 답변 정답률 곡선이 아니다.</p>'
    changed=[]
    for m,p in pairs.items():
        by={(r['query_id'],r['method']):r for r in rows}
        for qid in p['wins'][:2]+p['losses'][:2]:
            a=by[qid,'A'];b=by[qid,m];changed.append(dict(query_id=qid,method=m,question=a['question'],gold=a['gold_answer'],before=a['prediction'],after=b['prediction'],requirements=b.get('requirements'),added_sids=sorted(set(b['sids'])-set(a['sids'])),removed_sids=sorted(set(a['sids'])-set(b['sids']))))
    if changed:
        ss=lines(E/'recomp/cache/sentences.jsonl');html+='<h3>개선·악화 사례</h3>'
        for x in changed:
            html+=f'<details><summary>Q{x["query_id"]} · {esc(name(x["method"]))}: {esc(x["before"])} → {esc(x["after"])}</summary><p>{esc(x["question"])}</p><p>정답: {esc(x["gold"])}</p><p>정보 요구: {esc(str(x["requirements"]))}</p>'
            for label,key in [('새로 포함된 문장','added_sids'),('제외된 문장','removed_sids')]:
                html+=f'<h4>{label} · {len(x[key])}개</h4>'+''.join(f'<p>[{esc(ss[sid]["title"])}] {esc(ss[sid]["text"])}</p>' for sid in x[key][:5])
            html+='<p>여러 문장이 동시에 바뀌었으므로 개별 문장의 효과가 분리된 것은 아니다. 문장 목록은 앞의 5개를 표시한다.</p></details>'
    return html,dict(methods=s,paired=pairs,examples=changed)

def main():
    DEST.mkdir(parents=True,exist_ok=True);audit=read(O/'historical_audit.json');progress=read(O/'progress.json') if (O/'progress.json').exists() else {'stage':'prepared'}
    state=read(O/'pipeline_status.json') if (O/'pipeline_status.json').exists() else {'state':'prepared'}
    html='''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RECOMP 정보별 문장 선택 실험</title><style>body{background:#172227;color:#eff5f5;font:16px/1.7 system-ui;margin:0}main{max-width:1100px;margin:auto;padding:44px 28px}h1,h2,h3{line-height:1.4}h2{margin-top:48px;border-top:1px solid #40545b;padding-top:24px}th{color:#60d9c2;text-align:left}td,th{padding:12px;border-bottom:1px solid #40545b}table{width:100%;border-collapse:collapse;margin:20px 0}.scroll{overflow:auto}.box,details{background:#22353d;padding:20px;margin:16px 0;border-radius:8px}b{color:#60d9c2}small{color:#b6c8cb}svg{max-width:760px;width:100%}p{overflow-wrap:anywhere}summary{cursor:pointer}</style><main><small>RECOMP 후속 실험 · 2026-11-18</small><h1>질문의 여러 정보 요구를 반영하면<br>문장 선택이 개선되는가?</h1>'''
    html+=f'<div class="box">실행 상태: {esc(state["state"])} · {esc(progress["stage"])} · 기록 시각 {esc(progress.get("updated_at",cfg()["created_at"]))}</div>'
    html+='<h2>1. 가설과 통제 조건</h2><p>A는 공식 HotpotQA RECOMP 모델의 점수에 기존 동일 기사·동일 문장 중복 제거를 적용한 기준이다. B는 질문에서 생성한 2~4개 정보 요구의 점수를 반영한다. C는 정보별 점수에 반복 선택 감점을 더한다. B·C는 자체 수정이며 원 논문 방법이 아니다.</p><p>검색 Top-40, 답변 모델·프롬프트, 제목 표시를 고정했다. 선택 후에는 모두 원래 질문 점수순으로 배열한다. 선택 문장이 달라지면 절대 위치도 달라질 수 있다. B·C의 실제 입력 토큰 상한은 질문별 A 입력량이다. 문장 단위 선택으로 남는 토큰도 함께 기록한다.</p><p>기존 200질문 및 개발용 4질문을 제외하고 개발 30개(유형별 10개), 평가 100개(비교34·추론33·시간33)를 사전 고정했다. 질문 ID는 분리했으나 기사·주제는 공유할 수 있고 전체 자료의 근거 보존 통계는 과거에 관찰했다.</p>'
    html+='<h2>2. 기존 200질문 진단</h2>'+table(['구분','질문 수','그중 오답'],[[{'retrieval_missing':'Top-40부터 지정 근거 일부 누락','selection_missing':'Top-40에는 모두 있으나 RECOMP 선택 후 누락','all_gold_retained':'RECOMP 입력에 모든 지정 근거 보존'}[k],v['n'],v['wrong']] for k,v in audit['counts'].items()])
    html+=f'<p>검색된 지정 근거 중 하나 이상이 선택 과정에서 제외된 질문은 {audit["any_retrieved_fact_lost"]}/200개이다. 위 분류는 원인 확정이 아닌 진단이다. 검색 누락 질문에서도 선택 손실이 함께 발생할 수 있으며, 지정 근거가 모두 남았다는 사실이 답변의 충분조건은 아니다.</p>'
    for x in audit['examples']:
        html+=f'<details><summary>Q{x["query_id"]} · {esc(x["question_type"])} · {esc(x["prediction"])}</summary><p>{esc(x["question"])}</p><p>정답: {esc(x["gold_answer"])}</p>'
        for f in x['missing_facts']:html+=f'<blockquote>{esc(f["fact"])}</blockquote><small>{esc(f["title"])}</small>'
        html+='</details>'
    result={}
    for split,title in [('dev','3. 개발 30질문 비교'),('test','4. 별도 100질문 평가')]:
        body,s=block(split);html+='<h2>'+title+'</h2>'+body;result[split]=s
    if (O/'frozen_choice.json').exists():
        ch=read(O/'frozen_choice.json');html+=f'<p>개발 EM → F1 → 전처리 시간 순서의 사전 규칙에 따라 {esc(name(ch["selected"]))}를 평가 대상으로 고정했다. 개발 EM이 A보다 높았는가: {"예" if ch["dev_improved"] else "아니오"}. 평가 결과를 본 뒤 규칙을 변경하지 않는다.</p>'
    for split in ['dev','test']:
        dec=lines(O/f'{split}_decomposition.jsonl')
        if dec:html+=f'<p>{split} 정보 분해 {len(dec)}건 중 형식 오류·출력 제한으로 원 질문을 사용한 경우 {sum(bool(x["fallback"]) for x in dec)}건. 형식 통과가 의미적 정확성을 보장하지는 않는다.</p>'
    html+='<h2>5. 해석 범위와 비용</h2><p>전처리에는 정보 요구 생성 LLM 호출, 질문·정보 요구 인코딩, 점수 계산, 선택, 입력 구성을 포함한다. B·C가 공유한 분해 호출도 각각 단독 사용 시 필요한 비용으로 부과한다. 최초 검색과 오프라인 문장 분할·벡터화는 재사용했으며 미측정이다. 전처리+생성은 구간 측정값의 합이며 전체 검색 파이프라인 실측값이 아니다. RECOMP 인코더는 준비 단계에서 한 번 로드·워밍업하고, 그 로딩 시간은 별도 manifest에 남긴다. LLM 호출 시간에는 LLM 로딩이 포함된다.</p><p>동일 질문의 완전히 같은 입력은 답변과 생성 시간을 공유한다. 구성별 생성은 1회이고, 신뢰구간은 질문 유형을 유지한 대응 bootstrap 10,000회이다. 주제 의존성·생성 반복 변동을 반영하지 않는다. 정보별 선택 횟수는 실제 근거 충족의 보장이 아니며 정답 근거는 선택 함수에 전달하지 않는다.</p><p>EM은 정규화한 답변의 문자열 일치, F1은 토큰 겹침 기준이다. Q495의 Yes와 정답 Consistently처럼 의미 판단과 문자열 판정이 다를 수 있는 사례가 있다. EM 오답을 모두 근거 누락으로 해석하지 않는다. 첫 개발 분해 점검에서 단어 목록이 생성되어, 답변 평가 전에 예시·JSON 출력 제약을 보강했다. 보강 후에도 불필요한 날짜 요청 등 의미적 오류가 남을 수 있다.</p><p>기반 구현: <a href="https://github.com/carriex/recomp">RECOMP 공식 코드</a>. 공식 HotpotQA 추출 모델의 고정 가중치를 사용하며 정보별 점수·배정 규칙은 자체 수정이다.</p></main></html>'
    (DEST/'index.html').write_text(html);save(O/'summary.json',result)
    print(str(DEST/'index.html'))
if __name__=='__main__':main()
