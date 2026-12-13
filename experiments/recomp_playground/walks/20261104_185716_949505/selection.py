"""직접 고칠 선택 코드. 정답/근거 정보는 이 함수에 전달하지 않습니다."""
from collections import Counter


def adjusted_score(sentence, selected_per_article, penalty):
    """새 가설을 구현하려면 우선 이 함수만 수정하세요."""
    already_selected = selected_per_article[sentence['doc_id']]
    return sentence['score'] - penalty * already_selected


def select_sentences(ranked, *, mode, sentence_count, token_budget,
                     remove_duplicates, source_penalty, count_tokens):
    # 입력과 저장된 원본 점수를 변경하지 않고 새 목록에서 작업합니다.
    candidates = []
    seen = set()
    for sentence in ranked:
        key = (sentence['doc_id'], sentence['text'])
        if remove_duplicates and key in seen:
            continue
        seen.add(key)
        candidates.append(sentence)

    selected, trace = [], []
    article_counts = Counter()
    while candidates:
        if mode == 'sentences' and len(selected) >= sentence_count:
            break
        # 동점이면 저장된 순위가 앞선 문장. 각 선택 후 기사별 감점 재계산.
        index = max(range(len(candidates)), key=lambda i:
                    adjusted_score(candidates[i], article_counts, source_penalty))
        sentence = candidates[index]
        score = adjusted_score(sentence, article_counts, source_penalty)
        if mode == 'tokens' and count_tokens(selected + [sentence]) > token_budget:
            # 기존 실험과 같은 prefix 방식: 한도를 넘으면 종료합니다.
            # 이 문장을 건너뛰고 짧은 다음 문장을 넣는 방식은 아닙니다.
            break
        selected.append(sentence)
        trace.append({'sid': sentence['sid'], 'original_score': sentence['score'],
                      'adjusted_score': score,
                      'previous_sentences_from_article': article_counts[sentence['doc_id']]})
        article_counts[sentence['doc_id']] += 1
        candidates.pop(index)
    return selected, trace
