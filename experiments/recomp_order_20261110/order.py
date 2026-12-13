"""Pure permutation: article groups in first/highest-score appearance order."""
def reorder(selected, positions):
    article_order = {}
    for s in selected:
        article_order.setdefault(s['doc_id'], len(article_order))
    return sorted(selected, key=lambda s: (article_order[s['doc_id']], positions[str(s['sid'])], s['sid']))
