"""Passages from Wikisource text pages, the main namespace (D-182, 2026-11-25).

`wikisource_pages.py` reads scan pages (`Page:`); this reads a work's transcribed text, one page
per book (e.g. "Abridgement of Roman History/Book VII"), fetched once at a fixed revision through
the MediaWiki parse API and preserved byte for byte with its revision, retrieval time, hash, the
wiki's rights statement, and the page's own copyright notice. A page whose notice does not say
the work is in the public domain is refused: rights are read, never assumed (rule 17). The one
exception is a curator's recorded ruling (D-185): Latin Wikisource gives ancient texts no notice, and
the curator ruled them usable; the ruling is preserved with the copy as its rights, word for word.

A passage is one chapter: the paragraphs under a chapter heading (a Roman or Arabic numeral, as
the page gives it), joined by a space; on a page with no numbered headings, the paragraphs from one
"[n]" chapter mark to the next, as Latin Wikisource marks them (the mark itself left out). It is addressed book.chapter ("7.7"), the book given in the
source config, so a reference reads as the work is cited. Navigation lines, notes and the
licence box are not passages.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

from bs4 import BeautifulSoup

from .wikidata_identity import polite_get
from .wikidata_statements import REPOSITORY_ROOT

API = "https://{lang}.wikisource.org/w/api.php"
ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
PUBLIC_DOMAIN = re.compile(r"[^.]*\bin the public domain\b[^.]*\.")
SKIP_CLASSES = {"licenseContainer", "licenseBanner", "ws-noexport", "wst-header", "references", "reflist",
                "mw-references-wrap", "noprint", "navbox"}


class PassageNotFound(LookupError):
    """The text has no passage with the requested reference."""


def roman(numeral: str) -> int | None:
    numeral = numeral.strip().rstrip(".").upper()
    if numeral.isdigit():
        return int(numeral)
    if not numeral or any(c not in ROMAN for c in numeral):
        return None
    total = 0
    for i, c in enumerate(numeral):
        value = ROMAN[c]
        total += -value if i + 1 < len(numeral) and ROMAN[numeral[i + 1]] > value else value
    return total


def preserve_text(title: str, directory: Path, language: str = "en", ruling: dict[str, str] | None = None) -> Path:
    """Fetch a text page's current revision once and preserve the parse response with metadata.
    `ruling` ({"by", "on", "text"}): the curator's recorded rights ruling, used only when the page and
    its work's page give no public-domain notice (D-185)."""
    api = API.format(lang=language)
    response = polite_get(api, params={"action": "parse", "page": title, "prop": "text|revid|displaytitle",
                                       "redirects": 1, "format": "json", "formatversion": "2"})
    payload = response.content
    parsed = json.loads(payload)["parse"]
    notice, notice_page = _notice(parsed["text"]), parsed["title"]
    if not notice and "/" in parsed["title"]:  # a book's subpage: the work's main page carries the licence box
        notice_page = parsed["title"].split("/", 1)[0]
        main = polite_get(api, params={"action": "parse", "page": notice_page, "prop": "text", "format": "json",
                                       "formatversion": "2"}).json()["parse"]
        notice = _notice(main["text"])
    if not notice and not ruling:
        raise ValueError(f"Wikisource {parsed['title']}: neither it nor its work's page says the work is in the public domain")
    slug = re.sub(r"[^a-z0-9]+", "-", parsed["title"].lower()).strip("-")
    path = directory / f"wikisource-{language}-{slug}-r{parsed['revid']}.json"
    if path.exists():
        return path
    rights = polite_get(api, params={"action": "query", "meta": "siteinfo", "siprop": "rightsinfo",
                                     "format": "json"}).json()["query"]["rightsinfo"]
    directory.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    metadata = {
        "sourceSystem": "Wikisource",
        "sourceUri": f"https://{language}.wikisource.org/w/index.php?title={quote(parsed['title'].replace(' ', '_'))}"
                     f"&oldid={parsed['revid']}",
        "title": parsed["title"],
        "language": language,
        "revision": parsed["revid"],
        "retrievedAt": datetime.now(timezone.utc).isoformat(),
        "contentHash": hashlib.sha256(payload).hexdigest(),
        "publicDomainStatement": notice,
        "publicDomainStatedOn": f"https://{language}.wikisource.org/wiki/{quote(notice_page.replace(' ', '_'))}"
                                if notice else None,
        "rights": (f"{notice} (Wikisource, {notice_page})" if notice else
                   f"{ruling['text']} (ruling by {ruling['by']}, {ruling['on']}; the page gives no notice)")
                  + f" Transcription: {rights['text']} ({rights['url']}), as the wiki states it",
    }
    if not notice:
        metadata["rightsRuling"] = ruling
    path.with_suffix(".metadata.json").write_bytes((json.dumps(metadata, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return path


def _notice(html: str) -> str | None:
    """Every sentence of the page that says the work is in the public domain (the original's and the
    translation's, when the licence box gives them apart), in order."""
    text = re.sub(r"\s+", " ", BeautifulSoup(html, "html.parser").get_text(" "))
    found = list(dict.fromkeys(m.group(0).strip() for m in PUBLIC_DOMAIN.finditer(text)))
    return " ".join(found) if found else None


def _skipped(element) -> bool:
    for parent in [element, *element.parents]:
        classes = set(parent.get("class") or []) if hasattr(parent, "get") else set()
        if classes & SKIP_CLASSES or (hasattr(parent, "name") and parent.name in ("table", "figure", "style")):
            return True
    return False


def parse_chapters(html: str) -> dict[int, str]:
    """Chapter number -> its text: the paragraphs under each numbered h2-h4 heading."""
    soup = BeautifulSoup(html, "html.parser")
    for marker in soup.select("sup.reference, span.mw-editsection"):
        marker.decompose()
    root = soup.find(class_="mw-parser-output") or soup
    chapters: dict[int, list[str]] = {}
    current: int | None = None
    for element in root.find_all(["h2", "h3", "h4", "p"]):
        if element.name != "p":
            heading = element.get_text(" ", strip=True)
            current = roman(heading.split()[0]) if heading else None
            if heading.lower().startswith("notes"):
                break
            continue
        if current is None or _skipped(element):
            continue
        text = re.sub(r"\s+", " ", element.get_text()).strip()
        if len(text) >= 20:
            chapters.setdefault(current, []).append(text)
    if not chapters:
        chapters = _marked_chapters(root)
    return {n: " ".join(parts) for n, parts in chapters.items()}


CHAPTER_MARK = re.compile(r"^\[(\d+)\]\s*")


def _marked_chapters(root) -> dict[int, list[str]]:
    """Chapters by "[n]" marks at the head of a paragraph, for pages with no numbered headings."""
    chapters: dict[int, list[str]] = {}
    current: int | None = None
    for element in root.find_all("p"):
        if _skipped(element):
            continue
        text = re.sub(r"\s+", " ", element.get_text()).strip()
        mark = CHAPTER_MARK.match(text)
        if mark:
            current, text = int(mark.group(1)), text[mark.end():]
        if current is not None and len(text) >= 20:
            chapters.setdefault(current, []).append(text)
    return chapters


@dataclass(frozen=True)
class Edition:
    author: str
    title: str
    translator: str | None
    edition: str | None
    pages: tuple[dict[str, Any], ...]  # each: path, book, metadata
    passages: dict[str, tuple[str, int]]  # ref -> (text, index into pages)

    @property
    def citation(self) -> str:
        parts = [f"{self.author}, {self.title}", f"trans. {self.translator}" if self.translator else None,
                 self.edition, "transcribed on Wikisource"]
        return "; ".join(p for p in parts if p)

    def all_refs(self) -> list[str]:
        return list(self.passages)


def load_edition(paths: list[Path], books: list[str], *, author: str, title: str, translator: str | None = None,
                 edition: str | None = None) -> Edition:
    if len(paths) != len(books):
        raise ValueError("give one book number for each preserved page")
    pages, passages = [], {}
    for i, (path, book) in enumerate(zip(paths, books)):
        payload = path.read_bytes()
        metadata = json.loads(path.with_suffix(".metadata.json").read_text(encoding="utf-8"))
        if hashlib.sha256(payload).hexdigest() != metadata["contentHash"]:
            raise ValueError(f"{path.name} does not match its recorded hash")
        pages.append({"path": path, "book": book, "metadata": metadata})
        for chapter, text in parse_chapters(json.loads(payload)["parse"]["text"]).items():
            passages[f"{book}.{chapter}"] = (text, i)
    return Edition(author=author, title=title, translator=translator, edition=edition, pages=tuple(pages),
                   passages=passages)


def section_refs(edition: Edition, selection: str) -> list[str]:
    """Refs within an inclusive "book.chapter-book.chapter" range, or one book ("7")."""
    def key(ref: str) -> tuple[int, ...]:
        return tuple(int(n) for n in ref.split("."))
    if "-" not in selection:
        return [r for r in edition.all_refs() if r == selection or r.startswith(selection + ".")]
    first, last = (key(s) for s in selection.split("-"))
    return [r for r in edition.all_refs() if first <= key(r)[:len(first)] and key(r)[:len(last)] <= last]


def passage_observation(edition: Edition, ref: str) -> dict[str, Any]:
    """Return parameters for the `upsert_passage_observation` operation."""
    found = edition.passages.get(ref)
    if found is None:
        raise PassageNotFound(f"Wikisource {edition.title} {ref}")
    text, index = found
    page = edition.pages[index]
    metadata = page["metadata"]
    slug = re.sub(r"[^a-z0-9]+", "-", f"{edition.author} {edition.title}".lower()).strip("-")
    return {
        "id": f"chr:observation:wikisource:{metadata['language']}:{slug}:{ref}:r{metadata['revision']}",
        "label": f"{edition.author}, {edition.title} {ref}",
        "shortLabel": f"{edition.author} {ref}",
        "sourceSystem": "Wikisource",
        "locator": f"{metadata['sourceUri']} (chapter {ref.split('.')[-1]})",
        "passageText": text,
        "passageHash": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "editorialNotes": [],
        "language": metadata["language"],
        "workTitle": edition.title,
        "author": edition.author,
        "translator": edition.translator,
        "editionCitation": edition.citation,
        "rights": metadata["rights"],
        "sourceUri": metadata["sourceUri"],
        "sourceRevision": f"wikisource-{metadata['language']}:{metadata['revision']}",
        "retrievedAt": metadata["retrievedAt"],
        "contentHash": metadata["contentHash"],
        "rawPayloadUri": page["path"].resolve().relative_to(REPOSITORY_ROOT).as_posix(),
        "status": "observed",
    }
