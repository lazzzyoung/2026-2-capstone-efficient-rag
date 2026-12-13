"""Evidence-backed HTML exhibit for Q773; no model calls or edits to frozen run code."""
from pathlib import Path
from collections import Counter
import hashlib,html,json,re

H=Path(__file__).resolve().parent
R=H.parents[1]
E=R/'experiments/recomp_order_20261110'
OUT=R/'output/2026-11-10/RECOMP문장배치실험/OpenAI사례'
def read(p):return [json.loads(l) for l in p.open()]
def esc(x):return html.escape(str(x))
def main():
    requests={r['method']:r for r in read(E/'results/requests.jsonl') if r['query_id']==773}
    results={r['method']:r for r in read(E/'results/logical_results.jsonl') if r['query_id']==773}
    sentences={s['sid']:s for s in read(R/'experiments/recomp/cache/sentences.jsonl')}
    positions=json.loads((E/'positions.json').read_text())
    corpus=json.loads((R/'experiments/car/multihop_data/corpus.json').read_text())
    a=requests['recomp_dedup5746'];b=requests['recomp_article_order'];target=4785
    assert a['sids'][1]==b['sids'][30]==target
    assert len(a['sids'])==len(b['sids'])==116 and Counter(a['sids'])==Counter(b['sids'])
    assert a['expected_prompt_tokens']==b['expected_prompt_tokens']==6086
    for req in [a,b]:assert hashlib.sha256(req['prompt'].encode()).hexdigest()==req['prompt_sha256']
    groups=[]
    for sid in b['sids']:
        s=sentences[sid];pos=positions[str(sid)]
        assert corpus[s['doc_id']]['body'][pos:pos+len(s['text'])]==s['text']
        if not groups or groups[-1]['article_id']!=s['doc_id']:
            groups.append({'article_id':s['doc_id'],'title':s['title'],'sids':[]})
        groups[-1]['sids'].append(sid)
    assert [(g['article_id'],len(g['sids'])) for g in groups]==[(48,83),(99,21),(47,12)]
    assert all(positions[str(x)]<positions[str(target)] for x in b['sids'][:30])
    assert all(sentences[x]['doc_id']==48 for x in b['sids'][:31])
    for g in groups:
        assert [positions[str(s)] for s in g['sids']]==sorted(positions[str(s)] for s in g['sids'])
        g['highest_score_input_position']=min(a['sids'].index(s)+1 for s in g['sids'])
    assert [g['highest_score_input_position'] for g in groups]==[1,7,15]
    translations={
      5149:'이 거대 IT 기업은 일부 엔지니어가 내부적으로 “Apple GPT”라고 부르는 챗봇을 만들었지만, Apple은 이를 소비자에게 공개할 전략을 아직 정하지 않았다.',
      4785:'OpenAI는 GPT-4의 비전 기능을 곧 출시할 GPT-4 Turbo API와 함께 제공할 예정이라고 발표했다.',
      4642:'이것은 OpenAI, ChatGPT와 그 밖의 목표에 어떤 의미가 있을까?',
      4779:'OpenAI의 텍스트→이미지 모델 DALL-E 3는 ChatGPT-4와 Bing Chat에 먼저 도입된 뒤, 이제 API로도 이용할 수 있다.',
      4795:'OpenAI의 챗봇 앱은 모바일 다운로드 수에서 다른 앱들을 크게 앞서지만, 매출 기준으로는 1위 AI 앱이 아니다.'}
    def sentence_card(sid,index):
        s=sentences[sid]
        return f'''<article class="sentence {'target' if sid==target else ''}"><div class="label">입력 {index}번째 문장 {'· 추적 대상' if sid==target else ''}</div><p class="ko">{esc(translations[sid])}</p><p class="en" lang="en">{esc(s['text'])}</p><p class="source">기사 ① · 원문 문자 위치 {positions[str(sid)]:,} · 문장 ID {sid}</p></article>'''
    before=''.join(sentence_card(sid,i) for i,sid in enumerate(a['sids'][:3],1))
    after=''.join(sentence_card(b['sids'][i-1],i) for i in [30,31,32])
    audit=[]
    for i,sid in enumerate(b['sids'][:31],1):
        s=sentences[sid];audit.append(f'<tr class="{"highlight" if sid==target else ""}"><td>{i}</td><td>{a["sids"].index(sid)+1}</td><td>{positions[str(sid)]:,}</td><td lang="en">{esc(s["text"])}</td></tr>')
    group_rows=''.join(f'<tr><td>기사 {i}</td><td>{esc(g["title"])}</td><td>{len(g["sids"])}</td><td>{g["highest_score_input_position"]}번째</td></tr>' for i,g in enumerate(groups,1))
    question='2015년 말 설립되어 ChatGPT를 개발하고, GPT-4 Vision과 Turbo API를 제공하려는 조직은 어디인가?'
    page=f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RECOMP 문장 배치 · OpenAI 사례</title>
    <style>body{{margin:0;background:#172126;color:#f5f7f4;font:17px/1.7 Arial,sans-serif}}main{{max-width:1200px;margin:auto;padding:40px 24px 70px}}h1{{font-size:34px;line-height:1.4}}h2{{font-size:26px;margin-top:0}}h3{{font-size:21px}}p{{color:#c4d1d6}}a,.label,.eyebrow{{color:#65dcc0}}.eyebrow,.source{{font-size:13px}}section{{margin-top:42px;padding-top:32px;border-top:1px solid #42555f}}.grid{{display:grid;grid-template-columns:1fr 1fr;gap:20px}}.sentence{{background:#21323a;border:1px solid #42555f;border-radius:10px;padding:18px;margin:14px 0}}.target{{border:2px solid #65dcc0;background:#203c3b}}.ko{{font-size:19px;color:#f5f7f4}}.en{{font-size:14px;color:#b7c8cd}}.source{{margin-bottom:0}}.answer{{padding:15px 18px;background:#21323a;border-radius:10px}}.good{{color:#65dcc0}}.bad{{color:#ffad78}}.note{{padding:20px;background:#21323a;border-radius:12px}}.stat{{display:flex;gap:16px;flex-wrap:wrap}}.stat div{{background:#21323a;padding:12px 22px;border-radius:10px}}.stat strong{{font-size:27px;color:#65dcc0}}.formula{{font-size:27px;padding:22px;text-align:center;background:#203c3b;border-radius:10px;color:#65dcc0}}.track{{display:flex;gap:4px;height:64px;margin:12px 0}}.track span{{display:flex;align-items:center;justify-content:center;background:#334b55;min-width:38px}}.track .key{{background:#65dcc0;color:#172126;font-weight:bold}}.track .rest{{background:#303641}}.scroll{{overflow:auto}}table{{border-collapse:collapse;width:100%;font-size:15px}}td,th{{padding:11px;border-bottom:1px solid #42555f;text-align:left;vertical-align:top}}.highlight{{background:#203c3b}}summary{{cursor:pointer;color:#65dcc0;padding:10px 0}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.7 monospace;background:#101a1e;padding:18px}}.legend{{font-size:14px}}@media(max-width:780px){{.grid{{grid-template-columns:1fr}}h1{{font-size:27px}}.formula{{font-size:21px}}}}@media print{{body{{background:white;color:#111}}p,.label,.eyebrow,.good,.bad{{color:#111}}section{{break-before:page}}details{{display:none}}.sentence,.note,.answer,.stat div{{background:#eee}}}}</style></head><body><main>
    <p class="eyebrow">공통100질문 · RECOMP 순서 비교 · 실제 질문 #773</p><h1>같은 116문장, 핵심 문장의 위치는 2번째에서 31번째로 이동</h1>
    <p>{question} <strong>데이터셋 정답: OpenAI</strong></p><details><summary>전체 질문 원문</summary><p lang="en">{esc(a['question'])}</p></details>
    <div class="stat"><div>선택 문장<br><strong>116개 → 116개</strong></div><div>실제 LLM 입력<br><strong>6,086 → 6,086토큰</strong></div><div>원문 기사 수<br><strong>3개 → 3개</strong></div></div>
    <p>검색된 40개 문서 조각에서 토큰 한도 안에 들어가는 116문장을 선택했다. 문장·제목을 유지한 채 순서만 바꿨다. 선택 예산은 o200k 기준 5,746토큰이며, 실제 생성 모델의 토크나이저로 계산한 입력 토큰 수와는 단위가 다르다.</p>
    <section><h2>변경 전·후의 바로 앞뒤 문장</h2><p>입력 번호는 선택된 116문장을 LLM에 전달하는 순서다. 아래 인용문은 실제 입력 그대로이며, 한국어는 의미를 옮긴 번역이다. 모든 발췌 문장은 같은 기사 ①에 속한다.</p>
    <div class="grid"><div><h3>변경 전 · 관련성 점수순</h3>{before}<div class="answer">실제 답변: <strong class="good">OpenAI · 정답</strong></div></div><div><h3>변경 후 · 기사별 원문 순서</h3>{after}<div class="answer">실제 답변: <strong class="bad">Microsoft · 오답</strong></div></div></div>
    <p class="note">“앞뒤”는 LLM 입력에서 바로 앞뒤에 배치된 문장을 뜻한다. 원문 기사에서 선택되지 않은 중간 문장은 복원하지 않았다. 기사별로 정렬했다고 해서 온전한 원문 문맥이 복원된 것은 아니다.</p></section>
    <section><h2>왜 정확히 31번째가 되었나?</h2><p><strong>① 기사 묶음의 순서를 정했다.</strong> 선택된 문장 중 가장 높은 관련성 순위를 가진 기사를 먼저 배치했다. 기사 ①의 최고 문장은 기존 입력 1번째였으므로 첫 번째 기사 묶음이 됐다.</p>
    <div class="scroll"><table><tr><th>묶음</th><th>기사 제목</th><th>선택 문장 수</th><th>기존 최고 문장 순위</th></tr>{group_rows}</table></div>
    <p><strong>② 기사 ①의 83문장을 원문 등장 순서로 정렬했다.</strong> 추적 문장은 원문 문자 위치 13,537에 있다. 같은 기사에서 선택한 문장 중 정확히 30개가 이 위치보다 앞에 있었다.</p>
    <div class="formula">앞선 기사 문장 0개 + 같은 기사에서 먼저 나온 선택 문장 30개 + 해당 문장 1개 = 입력 31번째</div>
    <p><strong>③ 나머지 기사의 문장을 뒤에 배치했다.</strong> 전체 배열은 기사 ① 83문장 → 기사 ② 21문장 → 기사 ③ 12문장이다.</p>
    <div class="track" aria-label="기사1의 앞선 30문장, 대상 1문장, 나머지 52문장, 기사2의 21문장, 기사3의 12문장"><span style="flex:30">1~30</span><span class="key" style="flex:1">31</span><span style="flex:52">32~83</span><span class="rest" style="flex:21">84~104</span><span class="rest" style="flex:12">105~116</span></div>
    <p class="legend">기사 ①: 앞선 30개 + 해당 1개 + 뒤쪽 52개 = 83개 · 기사 ②: 21개 · 기사 ③: 12개. 띠는 순서와 구간을 표시하며 최소 표시 폭 때문에 정확한 길이 비율을 뜻하지 않는다.</p>
    <p>기존의 2번째는 질문 관련성 순서였고, 변경 후 31번째는 기사 원문의 위치 순서다. 문장의 점수를 다시 계산하거나 낮추지 않았다. 앞선 30개는 새로 추가한 문장이 아니라 이미 선택되어 있던 문장이다.</p>
    <details><summary>실제 앞선 30문장과 기존 위치 확인</summary><p>아래 목록은 모두 기사 ①의 선택 문장이다. 원문 문자 위치는 0부터 세며, 문장의 원문 위치를 대조해 정렬을 검증했다.</p><div class="scroll"><table><tr><th>변경 후 입력</th><th>변경 전 입력</th><th>원문 문자 위치</th><th>실제 문장</th></tr>{''.join(audit)}</table></div></details></section>
    <section><h2>확인된 이동과 답변 변화, 아직 확인하지 못한 원인</h2><div class="grid"><div class="note"><h3>확인된 사실</h3><p>같은 문장이 2번째에서 31번째로 이동했다. 바로 앞뒤 문장도 바뀌었다. 입력 문장 집합·제목·토큰 수는 동일했고, 답변은 OpenAI에서 Microsoft로 달라졌다.</p></div><div class="note"><h3>원인 후보</h3><p>질문에 직접 관련된 문장이 뒤로 밀리거나, 주변 문장과 기사 묶음이 바뀐 것이 답변에 영향을 주었을 가능성이 있다. 해당 문장 위치만 바꾼 실험은 아니므로 “31번째로 이동해서 틀렸다”고 확정할 수 없다.</p></div></div>
    <p>이 비교는 116문장 전체의 배치를 바꾼 단일 생성 비교다. 기사별 묶기와 기사 안의 원문 순서 효과도 별도로 분리하지 않았다. 전체100질문에서는 정답 수가 42개에서 39개로 바뀌었으며, 이 사례 하나로 모든 질문의 결과를 설명하지 않는다.</p>
    <details><summary>실제 입력 전체 · 변경 전</summary><pre>{esc(a['prompt'])}</pre></details><details><summary>실제 입력 전체 · 변경 후</summary><pre>{esc(b['prompt'])}</pre></details>
    <p class="source">근거: 저장된 requests.jsonl·logical_results.jsonl, sentences.jsonl, positions.json 및 원문 corpus.json의 직접 대조. 추가 LLM 호출 없음.</p></section></main></body></html>'''
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'index.html').write_text(page)
    proof={'query_id':773,'target_sid':target,'before_position':2,'after_position':31,'selected_sentences':116,'llama_input_tokens':6086,'target_original_character_position':positions[str(target)],'preceding_selected_same_article':30,'groups':groups,
      'before_neighbors':[sentences[s] for s in a['sids'][:3]],'after_neighbors':[sentences[s] for s in b['sids'][29:32]],
      'predictions':{m:r['prediction'] for m,r in results.items()},'same_sentence_multiset':True,'original_source_offsets_verified':True,
      'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [E/'results/requests.jsonl',E/'results/logical_results.jsonl',E/'positions.json',R/'experiments/recomp/cache/sentences.jsonl',R/'experiments/car/multihop_data/corpus.json']}}
    (OUT/'proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2))
    parent=OUT.parent/'index.html';text=parent.read_text();marker='<p id="openai-order-case"><a style="color:#65dcc0" href="OpenAI사례/index.html">OpenAI 사례: 변경 전·후 주변 문장과 31번째로 이동한 과정</a></p>'
    if 'id="openai-order-case"' not in text:text=text.replace('<h2>답변이 달라진 사례</h2>',marker+'<h2>답변이 달라진 사례</h2>');parent.write_text(text)
    print(json.dumps({'output':str(OUT/'index.html'),'verified_position':31,'same_article_predecessors':30,'input_tokens':6086},ensure_ascii=False))
if __name__=='__main__':main()
