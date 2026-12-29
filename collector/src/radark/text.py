import hashlib
import html
import re
from html.parser import HTMLParser


class _Stripper(HTMLParser):
    _SKIP = {"script", "style"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skipping = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in self._SKIP:
            self.skipping += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in self._SKIP and self.skipping:
            self.skipping -= 1

    def handle_data(self, data: str) -> None:
        if not self.skipping:
            self.parts.append(data)


def html_to_text(s: str | None) -> str:
    if not s:
        return ""
    for _ in range(3):
        u = html.unescape(s)
        if u == s:
            break
        s = u
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<li[^>]*>", "\n- ", s, flags=re.I)
    s = re.sub(r"</(p|div|li|h\d)\s*>", "\n\n", s, flags=re.I)
    p = _Stripper()
    p.feed(s)
    p.close()
    out = html.unescape("".join(p.parts))
    out = re.sub(r"[ \t\r\f\v]+", " ", out)
    out = re.sub(r" ?\n ?", "\n", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f]")  # C0 controls except \t and \n


def strip_control(s: str | None) -> str | None:
    """Drop NUL and other C0 control chars (Postgres text rejects \x00); keep tab and newline."""
    return _CONTROL.sub("", s) if s else s


def content_hash(title: str, organization: str | None, location: str | None) -> str:
    def norm(v: str | None) -> str:
        return re.sub(r"\s+", " ", (v or "").lower()).strip()

    key = "|".join(norm(v) for v in (title, organization, location))
    return hashlib.sha256(key.encode("utf-8")).hexdigest()
