"""Passages from Internet Archive book scans: the OCR text, page by page (D-182, 2026-11-25).

An item's page-indexed OCR (`_hocr_searchtext.txt.gz`, `_hocr_pageindex.json.gz`) and its page
numbers (`_page_numbers.json`) are fetched once and preserved byte for byte with the item's
metadata, retrieval time and hashes. The OCR's errors are kept as they are: a quotation must be
verbatim, and the observation says the text is uncorrected OCR.

Rights are read, never assumed (rule 17). The Archive "does not assert any new copyright"; the
book's own status is decided here by one rule, recorded with the reasoning: the item is not
access-restricted (not a lending copy), and the publication year, read from the item's metadata
and checked against the title page's text, is more than 95 years ago, so the book is in the US
public domain. Anything else is refused.

An older item has no page-indexed OCR, only its DjVu text layer (`_djvu.xml`, D-185): that file is
preserved instead, byte for byte (gzipped on disk), and read page by page the same way, with no
guessed page numbers to fall back on.

A passage is one printed page, addressed by its page number as printed in the running header
(the Archive's own page numbers are guessed and can be off by one; they are the fallback). The
running header is left out; footnotes stay in the page's text, since they cite the sources.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .wikidata_identity import polite_get
from .wikidata_statements import REPOSITORY_ROOT

DOWNLOAD = "https://archive.org/download/{id}/{id}_{suffix}"
US_TERM_YEARS = 95
FILES = ("hocr_searchtext.txt.gz", "hocr_pageindex.json.gz", "page_numbers.json")
DJVU = "djvu.xml"  # an older item's only text layer (D-185)
LANGUAGES = {"eng": "en", "english": "en", "lat": "la", "latin": "la", "grc": "grc", "ger": "de", "fre": "fr",
             "ita": "it"}
# the running header: "152 THE STRUGGLE CHAP." or "III BETWEEN OCTAVIAN AND ANTONY 153"
HEADER_NUMBER = re.compile(r"^(?:(\d{1,4})\s+[A-Z][A-Z .,'’]+|[A-Z][A-Z .,'’]+\s(\d{1,4}))$")
MARGIN_YEAR = re.compile(r"^\d{1,4}\s*[AB]\.?\s*[CDO0o]\.?$")  # "31 B.C.", as the OCR reads it


class PassageNotFound(LookupError):
    """The book has no page with the requested number."""


def public_domain_reason(metadata: dict[str, Any], title_text: str, today: datetime | None = None) -> str:
    """Why the item may be read, or ValueError: the US rule applied to the item's own dates."""
    if str(metadata.get("access-restricted-item", "")).lower() == "true":
        raise ValueError(f"{metadata.get('identifier')}: a lending copy (access-restricted), not a public text")
    year_text = str(metadata.get("date") or metadata.get("year") or "")[:4]
    if not year_text.isdigit():
        raise ValueError(f"{metadata.get('identifier')}: no publication year in the item's metadata")
    year, now = int(year_text), (today or datetime.now(timezone.utc)).year
    if year > now - US_TERM_YEARS - 1:
        raise ValueError(f"{metadata.get('identifier')}: published {year}, not yet in the US public domain "
                         f"(works published before {now - US_TERM_YEARS} are)")
    if year_text not in title_text:
        raise ValueError(f"{metadata.get('identifier')}: the title pages do not show the year {year}")
    return (f"Published {year} (the item's date, shown on its title pages), more than {US_TERM_YEARS} years ago: "
            f"in the public domain in the USA. Not access-restricted. The Internet Archive \"does not assert any "
            f"new copyright or other proprietary rights over any of the material in its database\" "
            f"(https://archive.org/developers/index.html).")


def preserve_item(identifier: str, directory: Path) -> Path:
    """Fetch an item's page-indexed OCR once and preserve it with metadata; return the text's path."""
    stem = directory / f"archive-{re.sub(r'[^a-z0-9]+', '-', identifier.lower())}"
    text_path = Path(f"{stem}.searchtext.txt.gz")
    if text_path.exists():
        return text_path
    djvu_path = Path(f"{stem}.djvu.xml.gz")
    if djvu_path.exists():
        return djvu_path
    record = polite_get(f"https://archive.org/metadata/{identifier}").json()
    item, names = record["metadata"], {f["name"] for f in record.get("files", [])}
    if all(f"{identifier}_{suffix}" in names for suffix in FILES):
        payloads = {suffix: polite_get(DOWNLOAD.format(id=identifier, suffix=suffix)).content for suffix in FILES}
        text = gzip.decompress(payloads["hocr_searchtext.txt.gz"]).decode("utf-8")
        paths = {"hocr_searchtext.txt.gz": text_path, "hocr_pageindex.json.gz": Path(f"{stem}.pageindex.json.gz"),
                 "page_numbers.json": Path(f"{stem}.page_numbers.json")}
    elif f"{identifier}_{DJVU}" in names:
        payloads = {DJVU: polite_get(DOWNLOAD.format(id=identifier, suffix=DJVU)).content}
        text = chr(10).join(" ".join(lines) for lines in _djvu_pages(payloads[DJVU]))
        text_path, paths = djvu_path, {DJVU: djvu_path}
    else:
        raise ValueError(f"{identifier}: neither page-indexed OCR nor a DjVu text layer to read")
    reason = public_domain_reason(item, text[:20000])
    directory.mkdir(parents=True, exist_ok=True)
    for suffix, path in paths.items():
        path.write_bytes(gzip.compress(payloads[suffix], mtime=0) if suffix == DJVU else payloads[suffix])
    metadata = {
        "sourceSystem": "Internet Archive",
        "identifier": identifier,
        "sourceUri": f"https://archive.org/details/{identifier}",
        "title": item.get("title"), "creator": item.get("creator"), "date": item.get("date"),
        "publisher": item.get("publisher"), "language": item.get("language"),
        "retrievedAt": datetime.now(timezone.utc).isoformat(),
        "hashes": {suffix: hashlib.sha256(payload).hexdigest() for suffix, payload in payloads.items()},
        "rights": reason,
        "ocr": "uncorrected OCR from the Archive's scan; errors kept as they are",
    }
    Path(f"{stem}.metadata.json").write_bytes((json.dumps(metadata, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return text_path


@dataclass(frozen=True)
class Edition:
    path: Path
    metadata: dict[str, Any]
    author: str
    title: str
    edition: str | None
    passages: dict[str, str]  # printed page number -> text

    @property
    def translator(self) -> None:
        return None

    @property
    def citation(self) -> str:
        parts = [f"{self.author}, {self.title}", self.edition, f"Internet Archive {self.metadata['identifier']} (OCR)"]
        return "; ".join(p for p in parts if p)

    def all_refs(self) -> list[str]:
        return list(self.passages)


def _stem(path: Path) -> str:
    for suffix in (".searchtext.txt.gz", ".djvu.xml.gz"):
        if str(path).endswith(suffix):
            return str(path)[: -len(suffix)]
    raise ValueError(f"{path.name}: not a preserved Internet Archive text")


def _djvu_pages(payload: bytes) -> list[list[str]]:
    """Each page's lines, in order, from a DjVu text layer: one OBJECT per leaf, one LINE of WORDs per line."""
    from xml.etree import ElementTree
    root = ElementTree.fromstring(payload)
    return [[" ".join((w.text or "").strip() for w in line.iter("WORD") if (w.text or "").strip())
             for line in page.iter("LINE")] for page in root.iter("OBJECT")]


def load_edition(path: Path, *, author: str, title: str, edition: str | None = None) -> Edition:
    stem = _stem(path)
    metadata = json.loads(Path(f"{stem}.metadata.json").read_text(encoding="utf-8"))
    if str(path).endswith(".djvu.xml.gz"):
        raw = {DJVU: gzip.decompress(path.read_bytes())}
    else:
        raw = {"hocr_searchtext.txt.gz": path.read_bytes(),
               "hocr_pageindex.json.gz": Path(f"{stem}.pageindex.json.gz").read_bytes(),
               "page_numbers.json": Path(f"{stem}.page_numbers.json").read_bytes()}
    for suffix, payload in raw.items():
        if hashlib.sha256(payload).hexdigest() != metadata["hashes"][suffix]:
            raise ValueError(f"{path.name}: {suffix} does not match its recorded hash")
    if DJVU in raw:
        pages, guessed = _djvu_pages(raw[DJVU]), {}
    else:
        text = gzip.decompress(raw["hocr_searchtext.txt.gz"]).decode("utf-8")
        pages = [text[entry[0]:entry[1]].split("\n")
                 for entry in json.loads(gzip.decompress(raw["hocr_pageindex.json.gz"]))]
        guessed = {p["leafNum"]: p.get("pageNumber") for p in json.loads(raw["page_numbers.json"])["pages"]}
    passages: dict[str, str] = {}
    for leaf, page_lines in enumerate(pages):
        lines = [line.strip() for line in page_lines if line.strip()]
        if not lines:
            continue
        guess = next((g for g in (guessed.get(leaf), guessed.get(leaf + 1)) if g and g.isdigit()), None)
        number, header_at = None, None
        for i, line in enumerate(lines[:4]):  # the running header, among margin years and side notes
            found = HEADER_NUMBER.match(line) if len(line) < 70 else None
            n = next((g for g in found.groups() if g), None) if found else None
            if n and (guess is None or abs(int(n) - int(guess)) <= 2):
                number, header_at = n, i
                break
        number = number or guess
        body = [l for i, l in enumerate(lines) if i != header_at and not (i < 4 and MARGIN_YEAR.match(l))]
        page = " ".join(body)
        if number and len(page) >= 200 and number not in passages:
            passages[number] = page
    ordered = dict(sorted(passages.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0))
    return Edition(path=path, metadata=metadata, author=author, title=title, edition=edition, passages=ordered)


def section_refs(edition: Edition, selection: str) -> list[str]:
    """Refs within an inclusive "first-last" page range."""
    first, last = (int(n) for n in selection.split("-"))
    return [r for r in edition.all_refs() if r.isdigit() and first <= int(r) <= last]


def _text_hash(edition: Edition) -> str:
    hashes = edition.metadata["hashes"]
    return hashes.get("hocr_searchtext.txt.gz") or hashes[DJVU]


def _language(code: Any) -> str:
    """The item's language as the observation records it; English when the item does not say."""
    code = (code[0] if isinstance(code, list) and code else code) or "eng"
    return LANGUAGES.get(str(code).strip().lower(), str(code).strip().lower())


def passage_observation(edition: Edition, ref: str) -> dict[str, Any]:
    """Return parameters for the `upsert_passage_observation` operation."""
    text = edition.passages.get(ref)
    if text is None:
        raise PassageNotFound(f"Internet Archive {edition.metadata['identifier']} p. {ref}")
    identifier = edition.metadata["identifier"]
    return {
        "id": f"chr:observation:archive:{re.sub(r'[^a-z0-9]+', '-', identifier.lower())}:p{ref}",
        "label": f"{edition.author}, {edition.title}, p. {ref}",
        "shortLabel": f"{edition.author.split()[-1]} p. {ref}",
        "sourceSystem": "Internet Archive",
        "locator": f"{edition.metadata['sourceUri']} (printed page {ref})",
        "passageText": text,
        "passageHash": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "editorialNotes": [edition.metadata["ocr"]],
        "language": _language(edition.metadata.get("language")),
        "workTitle": edition.title,
        "author": edition.author,
        "translator": None,
        "editionCitation": edition.citation,
        "rights": edition.metadata["rights"],
        "sourceUri": edition.metadata["sourceUri"],
        "sourceRevision": f"archive:{identifier}:{_text_hash(edition)[:8]}",
        "retrievedAt": edition.metadata["retrievedAt"],
        "contentHash": _text_hash(edition),
        "rawPayloadUri": edition.path.resolve().relative_to(REPOSITORY_ROOT).as_posix(),
        "status": "observed",
    }
