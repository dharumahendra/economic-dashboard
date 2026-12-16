"""Reading the ASP.NET (SharePoint) pages of bi.go.id: tables, labelled fields and form postbacks.

BI has no public API for these statistics. Its pages show the newest ten rows and offer a date
filter and an "Unduh" (export) button; both are form postbacks that must send back the page's
hidden fields (`__VIEWSTATE` and friends).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urlencode

from i360_pipeline.sources import ParseError

_INVISIBLE = re.compile("[​‌‍⁠﻿]")
_POSTBACK = re.compile(r"__doPostBack\('([^']+)'")
_BLOCK_TAGS = frozenset({"p", "div", "li", "br", "tr", "table", "ul", "ol", "h1", "h2", "h3", "h4"})


def clean(text: str) -> str:
    """Drop zero-width characters (BI's editor leaves many) and collapse whitespace."""
    return " ".join(_INVISIBLE.sub("", text).split())


@dataclass
class Cell:
    parts: list[str] = field(default_factory=list)
    href: str | None = None

    @property
    def text(self) -> str:
        return clean("".join(self.parts))


@dataclass
class _Field:
    """A `<div aria-labelledby=...>` content field being read; `depth` counts its open divs."""

    label_id: str
    depth: int = 1
    parts: list[str] = field(default_factory=list)


class Page(HTMLParser):
    """One parsed page. Comments, scripts and styles are ignored."""

    def __init__(self, payload: bytes) -> None:
        super().__init__(convert_charrefs=True)
        self.hidden: dict[str, str] = {}
        self.names: dict[str, str] = {}  # input id -> input name
        self.postbacks: list[str] = []
        self.tables: list[list[list[Cell]]] = []
        self.title = ""
        self._labels: dict[str, str] = {}  # label id -> label text
        self._fields: dict[str, str] = {}  # label id -> field text, one line per block
        self._open_tables: list[list[list[Cell]]] = []
        self._cell: Cell | None = None
        self._skip = 0
        self._in_title = False
        self._label: str | None = None
        self._field: _Field | None = None
        self.feed(payload.decode("utf-8", errors="replace"))
        self.close()

    def field_text(self, label: str) -> str | None:
        """Text of the content field whose (hidden) label reads `label`."""
        for label_id, text in self._labels.items():
            if clean(text) == label and label_id in self._fields:
                lines = (clean(line) for line in self._fields[label_id].split("\n"))
                return "\n".join(line for line in lines if line)
        return None

    def table_with(self, *headers: str) -> list[list[Cell]] | None:
        """The first table whose first row holds all of `headers`."""
        for table in self.tables:
            if table and set(headers) <= {cell.text for cell in table[0]}:
                return table
        return None

    # --- HTMLParser callbacks ---

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: v or "" for k, v in attrs}
        if tag in ("script", "style"):
            self._skip += 1
        elif tag == "title":
            self._in_title = not self.title
        elif tag == "input":
            self._input(a)
        elif tag == "table":
            self._open_tables.append([])
        elif tag == "tr" and self._open_tables:
            self._open_tables[-1].append([])
        elif tag in ("td", "th") and self._open_tables and self._open_tables[-1]:
            self._cell = Cell()
            self._open_tables[-1][-1].append(self._cell)
        elif tag == "a":
            href = a.get("href", "")
            self.postbacks += _POSTBACK.findall(href)
            if self._cell is not None and self._cell.href is None:
                self._cell.href = href or None

        if tag == "div" and self._field is not None:
            self._field.depth += 1
        elif tag == "div" and a.get("aria-labelledby"):
            self._field = _Field(a["aria-labelledby"])
        elif tag == "div" and a.get("id", "").endswith("_label"):
            self._label = a["id"]
            self._labels[self._label] = ""
        if tag in _BLOCK_TAGS and self._field is not None:
            self._field.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)
        elif tag == "title":
            self._in_title = False
        elif tag in ("td", "th"):
            self._cell = None
        elif tag == "table" and self._open_tables:
            self.tables.append(self._open_tables.pop())
            self._cell = None

        if self._field is not None:
            if tag in _BLOCK_TAGS:
                self._field.parts.append("\n")
            if tag == "div":
                self._field.depth -= 1
                if self._field.depth == 0:
                    self._fields.setdefault(self._field.label_id, "".join(self._field.parts))
                    self._field = None
        elif tag == "div":
            self._label = None

    def handle_data(self, data: str) -> None:
        if self._skip:
            return
        if self._in_title:
            self.title = clean(f"{self.title} {data}")
        if self._cell is not None:
            self._cell.parts.append(data)
        if self._field is not None:
            # A line break in the source is only whitespace; blocks add the real line breaks.
            self._field.parts.append(re.sub(r"\s+", " ", data))
        elif self._label is not None:
            self._labels[self._label] += data

    def _input(self, a: dict[str, str]) -> None:
        name = a.get("name")
        if not name:
            return
        if a.get("type", "").lower() == "hidden":
            self.hidden[name] = a.get("value", "")
        if a.get("id"):
            self.names[a["id"]] = name


def date_filter_form(page: Page, start: date, end: date, *, export: bool) -> bytes:
    """Form body that filters the page's table to `start`..`end`.

    With `export` the response is the filtered table as a spreadsheet, otherwise the page again.
    """
    form = dict(page.hidden)
    form[_name(page, ("TextBoxDateStart", "TextBoxFrom"))] = f"{start:%d/%m/%Y}"
    form[_name(page, ("TextBoxDateEnd", "TextBoxDateTo"))] = f"{end:%d/%m/%Y}"
    if export:
        target = next((p for p in page.postbacks if p.endswith("$ButtonExport")), None)
        if target is None:
            raise ParseError("bi: the page has no export button")
        form["__EVENTTARGET"], form["__EVENTARGUMENT"] = target, ""
    else:
        button = next(
            (n for n in page.names.values() if n.endswith(("$ButtonSearch", "$ButtonCari"))), None
        )
        if button is None:
            raise ParseError("bi: the page has no search button")
        form[button] = "Cari"
    return urlencode(form).encode()


def _name(page: Page, ids: Iterable[str]) -> str:
    for field_id in ids:
        if field_id in page.names:
            return page.names[field_id]
    raise ParseError("bi: the page has no date filter")
