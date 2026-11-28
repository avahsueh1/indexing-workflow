"""Document caps applied to a fixed ranking, without changing relevance scores."""
from collections import Counter

def diversify(ranking, passages, top_k=10, max_per_document=2):
    if top_k < 1 or (max_per_document is not None and max_per_document < 1):
        raise ValueError("Limits must be positive")
    counts, seen, selected = Counter(), set(), []
    for i, score in ranking:
        if i in seen:
            continue
        seen.add(i)
        doc = passages[i].document_id
        if max_per_document is not None and counts[doc] >= max_per_document:
            continue
        selected.append((i, score))
        counts[doc] += 1
        if len(selected) == top_k:
            break
    return selected
