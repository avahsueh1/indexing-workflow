"""Input adapters and offset-preserving passages. No evaluation labels are read here."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re


@dataclass(frozen=True)
class Document:
    id: str
    corpus: str
    title: str
    text: str
    source_url: str = ""
    source_type: str = "user_input"
    published: str = ""


@dataclass(frozen=True)
class Passage:
    id: str
    document_id: str
    corpus: str
    text: str
    start: int
    end: int
    source_url: str
    title: str
    source_type: str


class _HTMLText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.skip += 1
        if tag in {"p", "div", "h1", "h2", "h3", "li", "br"} and not self.skip:
            self.parts.append("\n\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.skip = max(0, self.skip - 1)

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def read_documents(path: str | Path) -> list[Document]:
    path = Path(path)
    if path.is_file():
        if path.suffix.lower() != ".jsonl":
            raise ValueError("Pass a JSONL file or a folder containing .txt/.md/.html files")
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        docs = []
        for row in rows:
            for field in ("id", "corpus", "title", "text"):
                if not isinstance(row.get(field), str) or not row[field].strip():
                    raise ValueError(f"Document requires nonempty string {field}")
            docs.append(Document(**{k: row[k] for k in Document.__dataclass_fields__ if k in row}))
    elif path.is_dir():
        docs = []
        for file in sorted(path.rglob("*")):
            if not file.is_file() or file.suffix.lower() not in {".txt", ".md", ".html", ".htm"}:
                continue
            rel = file.relative_to(path).as_posix()
            text = file.read_text(encoding="utf-8")
            if file.suffix.lower() in {".html", ".htm"}:
                parser = _HTMLText()
                parser.feed(text)
                text = "".join(parser.parts)
            if text.strip():
                docs.append(Document(sha256(rel.encode()).hexdigest()[:16],
                                     file.parent.relative_to(path).as_posix(), file.stem, text))
    else:
        raise ValueError(f"Input does not exist: {path}")
    if not docs:
        raise ValueError("No supported, nonempty documents found")
    if len({d.id for d in docs}) != len(docs):
        raise ValueError("Duplicate document IDs")
    return docs


def make_passages(docs: list[Document], max_words: int = 160) -> list[Passage]:
    if max_words < 1:
        raise ValueError("max_words must be positive")
    passages = []
    for doc in docs:
        ordinal = 0
        for paragraph in re.finditer(r"\S(?:[^\n]|\n(?!\s*\n))*", doc.text):
            words = list(re.finditer(r"\S+", paragraph.group()))
            for i in range(0, len(words), max_words):
                start = paragraph.start() + words[i].start()
                end = paragraph.start() + words[min(i + max_words, len(words)) - 1].end()
                passages.append(Passage(f"{doc.id}:p{ordinal:03d}", doc.id, doc.corpus,
                                        doc.text[start:end], start, end, doc.source_url,
                                        doc.title, doc.source_type))
                ordinal += 1
    return passages


def corpus_hash(docs: list[Document]) -> str:
    canonical = json.dumps([asdict(d) for d in sorted(docs, key=lambda d: d.id)],
                           ensure_ascii=False, sort_keys=True).encode()
    return sha256(canonical).hexdigest()
