"""Read illustration cards from Storybook Kit's HTML contact sheet."""

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

RASTER_DATA_URL = re.compile(r"data:image/(?:jpeg|png|webp|gif);base64,[A-Za-z0-9+/]+={0,2}")


@dataclass
class Illustration:
    source: str = ""
    alt: str = ""
    caption_parts: list[str] = field(default_factory=list)

    @property
    def caption(self) -> str:
        return " ".join("".join(self.caption_parts).split()) or self.alt


class ContactSheet(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.cards: list[Illustration] = []
        self.current: Illustration | None = None
        self.in_caption = False

    def handle_starttag(self, tag, attrs):
        if tag == "figure":
            self.current = Illustration()
            self.in_caption = False
        elif tag == "img" and self.current and not self.current.source:
            image = dict(attrs)
            self.current.source = image.get("src") or ""
            self.current.alt = image.get("alt") or ""
        elif tag == "figcaption":
            self.in_caption = True

    def handle_endtag(self, tag):
        if tag == "figcaption":
            self.in_caption = False
        elif tag == "figure" and self.current:
            if self.current.source:
                self.cards.append(self.current)
            self.current = None
            self.in_caption = False

    def handle_data(self, text):
        if self.current and self.in_caption:
            self.current.caption_parts.append(text)


def read_contact_sheet(path: Path) -> list[Illustration]:
    parser = ContactSheet()
    parser.feed(path.read_text(encoding="utf-8-sig"))
    parser.close()
    return parser.cards
