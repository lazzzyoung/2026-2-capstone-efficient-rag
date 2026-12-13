"""질문 하나의 RECOMP 입력·점수·중복·선택을 직접 확인합니다. 모델/LLM 호출 없음."""
from pathlib import Path
import argparse
from collections import Counter
from datetime import datetime
import importlib.util
import json
import sys

H = Path(__file__).resolve().parent
E = H.parent
sys.path[:0] = [str(E / 'recomp'), str(E / 'car')]
import tiktoken
from common import evidence_metrics, readlines
import config
from selection import select_sentences

spec = importlib.util.spec_from_file_location('shared_prompt', E / 'car/run.py')
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--query-id', type=int, choices=[0, 922, 1222, 179], default=0,
                        help='평가 100질문과 겹치지 않는 기존 개발용 질문')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--count', type=int, help='문장 수 제한')
    group.add_argument('--budget', type=int, help='전체 입력 o200k 토큰 한도')
    parser.add_argument('--dedup', action=argparse.BooleanOptionalAction,
                        default=config.REMOVE_EXACT_DUPLICATES)
    parser.add_argument('--penalty', type=float, default=config.SOURCE_PENALTY)
    parser.add_argument('--show', type=int, default=5, help='화면에 보여줄 상위 문장 수')
    args = parser.parse_args()
    if args.penalty < 0 or args.show < 1 or (args.count is not None and args.count < 1) or (args.budget is not None and args.budget < 1):
        parser.error('개수/한도는 양수, 감점은 0 이상이어야 합니다.')
    mode = 'sentences' if args.count is not None else 'tokens' if args.budget is not None else config.MODE
    count = args.count if args.count is not None else config.SENTENCE_COUNT
    budget = args.budget if args.budget is not None else config.TOKEN_BUDGET
    q = next(q for q in readlines(E / 'car/results/multihop_top40/retrievals.jsonl') if q['query_id'] == args.query_id)
    ranking = next(r for r in readlines(E / 'recomp/results/rankings.jsonl') if r['query_id'] == args.query_id)
    sentences = {s['sid']: s for s in readlines(E / 'recomp/cache/sentences.jsonl')}
    chunks = {int(k): v for k, v in json.loads((E / 'recomp/cache/chunks.json').read_text()).items()}
    gold = json.loads((E / 'car/multihop_data/MultiHopRAG.json').read_text())[args.query_id]['evidence_list']
    ranked = [dict(sentences[sid], score=score, original_rank=i+1) for i, (sid, score) in
              enumerate(zip(ranking['sids'], ranking['scores'], strict=True))]
    enc = tiktoken.get_encoding('o200k_base')
    def prompt(ss):
        return cp.prompt(q['query'], [(s['title'], s['text']) for s in ss])
    def tokens(ss):
        return len(enc.encode(prompt(ss)))
    if mode == 'tokens' and tokens([]) > budget:
        parser.error('질문과 지시문만으로도 토큰 한도를 초과합니다.')
    selected, trace = select_sentences(ranked, mode=mode, sentence_count=count, token_budget=budget,
        remove_duplicates=args.dedup, source_penalty=args.penalty, count_tokens=tokens)
    seen, pairs = {}, []
    for sentence in ranked:
        key = sentence['doc_id'], sentence['text']
        if key in seen:
            pairs.append({'first': seen[key], 'repeat': sentence})
        else:
            seen[key] = sentence
    before = evidence_metrics(gold, ranked, chunks)
    after = evidence_metrics(gold, selected, chunks)
    article_counts = Counter(s['doc_id'] for s in selected)
    retrieval_rank = {c['chunk_id']: c['rank'] for c in q['top40']}
    lines = [f'질문 ID {args.query_id} / {q["question_type"]}', q['query'], '',
             '1. 검색 결과: 기존에 검색한 문서 조각 40개를 사용합니다.',
             '   chunk_id는 저장된 조각의 식별번호이며 검색 순위가 아닙니다.',
             f'2. 문장 후보: 40조각 안에서 분리된 {len(ranked)}개 문장 출현을 비교합니다.',
             '   같은 문장이라도 겹치는 두 조각에 있으면 후보가 둘입니다.',
             '3. 질문 전체와 문장별 모델 벡터의 내적 점수로 정렬합니다.',
             '   질문은 홉별로 분해하지 않습니다. 아래 점수는 이미 계산한 값입니다.',
             '   현재 실행은 모델 추론을 다시 수행하지 않습니다.', '']
    for s in ranked[:args.show]:
        lines += [f"원래 {s['original_rank']}위 | 점수 {s['score']:.6f} | 기사 {s['doc_id']} | 조각 ID {s['chunk_id']} (검색 {retrieval_rank[s['chunk_id']]}위) | 문장 ID {s['sid']}",
                  s['title'], s['text'], '']
    lines += [f'4. 중복 판정: (기사 ID, 문장 문자열) 완전 일치. 중복 출현 {len(pairs)}개.',
              f'   중복 제거 사용: {args.dedup}. 의미 유사도 임계값은 사용하지 않습니다.']
    for pair in pairs[:2]:
        a, b = pair['first'], pair['repeat']
        lines += [f"   기사 {a['doc_id']} / 문장 {a['sid']}·{b['sid']} / 조각 ID {a['chunk_id']}·{b['chunk_id']}",
                  '   ' + a['text']]
    lines += ['', f'5. 최종 선택: mode={mode}, 문장 수 기준={count}, 토큰 한도={budget}, 기사 반복 감점={args.penalty}',
              '   문장 모드에서는 토큰 한도를, 토큰 모드에서는 문장 수 기준을 적용하지 않습니다.',
              f'   {len(selected)}문장 / {len(article_counts)}기사 / 전체 입력 {tokens(selected)}토큰',
              f'   기사별 선택 수: {dict(article_counts)}', '']
    for s, step in list(zip(selected, trace))[:args.show]:
        lines += [f"선택 문장 {s['sid']} | 원래 {s['original_rank']}위 | 원점수 {step['original_score']:.6f} → 조정 {step['adjusted_score']:.6f}", s['text'], '']
    lines += ['6. 선택이 끝난 뒤 지정 근거 보존 여부를 평가합니다. 정답 정보는 선택 함수에 전달하지 않습니다.',
              f"   선택 전 근거 {sum(before['kept'])}/{len(gold)}, 선택 후 {sum(after['kept'])}/{len(gold)}",
              '   지정 근거 개수는 추론 홉 수와 같다고 단정할 수 없습니다.']
    for i, (g, b, a) in enumerate(zip(gold, before['kept'], after['kept'])):
        lines += [f"   근거 {i+1}: 후보에 있음={b}, 선택 후 남음={a}", '   기사: '+g['title'], '   내용: '+g['fact']]
    out = H / 'walks' / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    out.mkdir(parents=True, exist_ok=False)
    (out / '설명.txt').write_text('\n'.join(lines)+'\n')
    (out / '입력문.txt').write_text(prompt(selected))
    (out / 'trace.json').write_text(json.dumps(dict(query=q, ranked=ranked, selected=selected,
        selection_trace=trace, duplicates=pairs, settings=dict(mode=mode,count=count,budget=budget,dedup=args.dedup,penalty=args.penalty),
        evaluation_only=dict(gold=gold, before=before, after=after)), ensure_ascii=False, indent=2))
    for filename in ['config.py', 'selection.py', 'walk.py']:
        (out / filename).write_bytes((H / filename).read_bytes())
    print('\n'.join(lines))
    print(f'\n전체 기록: {out}')


if __name__ == '__main__':
    main()
