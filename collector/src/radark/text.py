import hashlib
import html
import re
from html.parser import HTMLParser


class _Stripper(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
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


def content_hash(title: str, organization: str | None, location: str | None) -> str:
    def norm(v: str | None) -> str:
        return re.sub(r"\s+", " ", (v or "").lower()).strip()

    key = "|".join(norm(v) for v in (title, organization, location))
    return hashlib.sha256(key.encode("utf-8")).hexdigest()
