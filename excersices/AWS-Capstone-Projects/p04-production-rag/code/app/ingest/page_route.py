"""Page routing: send each page to the cheapest method that works (course Module 5).

route_page decides per page: a page with a text layer is read directly; a page with almost no text
but an image is OCR'd as a whole; anything else has no content and must fail loudly.
needs_vlm decides after OCR: output that is very short or mostly non-words is escalated to a vision
model. Block-level routing (tables to Markdown, logos skipped) is not built; see code/README.md.
"""

from enum import Enum


class PageRoute(str, Enum):
    TEXT = "text"
    OCR_PAGE = "ocr_page"
    NO_CONTENT = "no_content"


def route_page(text_chars: int, has_image: bool, min_chars: int = 50) -> PageRoute:
    if text_chars >= min_chars:
        return PageRoute.TEXT
    return PageRoute.OCR_PAGE if has_image else PageRoute.NO_CONTENT


def needs_vlm(ocr_text: str, min_chars: int = 20, min_word_share: float = 0.5) -> bool:
    if len(ocr_text.strip()) < min_chars:
        return True
    words = ocr_text.split()
    if not words:
        return True
    real_words = sum(1 for word in words if word.isalpha() and len(word) > 1)
    return real_words / len(words) < min_word_share
