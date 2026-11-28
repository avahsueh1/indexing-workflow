"""Pack adjacent source spans without changing text, offsets, or word coverage."""
from dataclasses import replace
import re

from .data import make_passages


def packed_passages(documents, max_words=160, token_count=None, max_tokens=400):
    if max_words < 1 or max_tokens < 1:
        raise ValueError("Chunk limits must be positive")
    output = []
    for doc in documents:
        blocks = []
        for p in make_passages([doc], max_words):
            words = list(re.finditer(r"\S+", p.text))
            start = 0
            while start < len(words):
                end = len(words)
                if token_count is not None:
                    lo, hi = start + 1, len(words)
                    while lo <= hi:
                        mid = (lo + hi) // 2
                        text = p.text[words[start].start():words[mid - 1].end()]
                        if token_count(text) <= max_tokens:
                            end, lo = mid, mid + 1
                        else:
                            hi = mid - 1
                    if hi < start + 1:
                        raise ValueError("One source word exceeds the token budget; use a character-aware adapter")
                a, b = p.start + words[start].start(), p.start + words[end - 1].end()
                blocks.append(replace(p, start=a, end=b, text=doc.text[a:b]))
                start = end
        current = None
        ordinal = 0
        for block in blocks:
            combined = doc.text[current.start:block.end] if current else block.text
            fits = len(combined.split()) <= max_words and (token_count is None or token_count(combined) <= max_tokens)
            if current is not None and fits:
                current = replace(current, end=block.end, text=combined)
            else:
                if current is not None:
                    output.append(replace(current, id=f"{doc.id}:c{ordinal:04d}"))
                    ordinal += 1
                current = block
        if current is not None:
            output.append(replace(current, id=f"{doc.id}:c{ordinal:04d}"))
    return output
