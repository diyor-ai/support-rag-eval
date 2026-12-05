"""Split corpus documents into chunks.

Rule: each document is split into its `##` sections. Consecutive sections are packed greedily into
one chunk while the chunk stays within MAX_TOKENS (multilingual-e5-base tokenizer, counted on the
text that is embedded, without the `passage: ` prefix). A single section longer than MAX_TOKENS is
split at blank lines (paragraphs, list blocks and tables stay whole). There is no overlap.

Each chunk's text starts with a heading path: "<doc title> / <section heading>[ / ...]".
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path

from tokenizers import Tokenizer

MAX_TOKENS = 300
TOKENIZER = "intfloat/multilingual-e5-base"
DISCLAIMER = "*Fictional company — demo data*"


@dataclass
class Chunk:
    chunk_id: str  # e.g. "RET-01#2"
    doc_id: str
    title: str
    headings: list[str]
    text: str  # heading path + body; this is what is indexed and shown to the model
    n_tokens: int

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Document:
    doc_id: str
    title: str
    sections: list[tuple[str, str]]  # (heading, body)


def load_document(path: Path) -> Document:
    raw = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", raw, re.S)
    if not match:
        raise ValueError(f"{path}: no front matter")
    meta = match.group(1)
    doc_id = re.search(r"^id:\s*(\S+)\s*$", meta, re.M).group(1)
    title = re.search(r'^title:\s*"?(.*?)"?\s*$', meta, re.M).group(1)
    body = raw[match.end():]
    body = re.sub(r"^# .*\n", "", body.lstrip("\n"), count=1)  # the H1 repeats the title
    body = body.replace(DISCLAIMER, "")

    sections: list[tuple[str, str]] = []
    heading, lines = "", []
    for line in body.splitlines():
        if line.startswith("## "):
            if heading or "".join(lines).strip():
                sections.append((heading, "\n".join(lines).strip()))
            heading, lines = line[3:].strip(), []
        else:
            lines.append(line)
    sections.append((heading, "\n".join(lines).strip()))
    sections = [(h, b) for h, b in sections if b]
    return Document(doc_id, title, sections)


def load_corpus(corpus_dir: Path) -> list[Document]:
    return [load_document(p) for p in sorted(corpus_dir.glob("*.md")) if p.name != "README.md"]


def _render(title: str, parts: list[tuple[str, str]]) -> tuple[list[str], str]:
    headings = [h for h, _ in parts if h]
    unique = list(dict.fromkeys(headings))
    path = " / ".join([title] + unique)
    body = "\n\n".join(f"## {h}\n{b}" if h else b for h, b in parts)
    return unique, f"{path}\n\n{body}"


def chunk_document(doc: Document, tokenizer: Tokenizer, max_tokens: int = MAX_TOKENS) -> list[Chunk]:
    def count(text: str) -> int:
        return len(tokenizer.encode(text, add_special_tokens=False).ids)

    # Units: whole sections, or paragraph blocks of a section that is too long on its own.
    units: list[tuple[str, str]] = []
    for heading, body in doc.sections:
        if count(_render(doc.title, [(heading, body)])[1]) <= max_tokens:
            units.append((heading, body))
            continue
        for block in re.split(r"\n\s*\n", body):
            if block.strip():
                units.append((heading, block.strip()))

    groups: list[list[tuple[str, str]]] = []
    for unit in units:
        if groups and count(_render(doc.title, groups[-1] + [unit])[1]) <= max_tokens:
            groups[-1].append(unit)
        else:
            groups.append([unit])

    chunks = []
    for number, group in enumerate(groups, 1):
        # Paragraph blocks of one section share its heading; merge them back for display.
        merged: list[tuple[str, str]] = []
        for heading, body in group:
            if merged and merged[-1][0] == heading:
                merged[-1] = (heading, merged[-1][1] + "\n\n" + body)
            else:
                merged.append((heading, body))
        headings, text = _render(doc.title, merged)
        chunks.append(Chunk(f"{doc.doc_id}#{number}", doc.doc_id, doc.title, headings, text, count(text)))
    return chunks


def chunk_corpus(corpus_dir: Path, max_tokens: int = MAX_TOKENS) -> list[Chunk]:
    tokenizer = Tokenizer.from_pretrained(TOKENIZER)
    return [c for doc in load_corpus(corpus_dir) for c in chunk_document(doc, tokenizer, max_tokens)]
