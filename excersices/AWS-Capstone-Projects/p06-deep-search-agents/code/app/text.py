"""Text helpers shared by the planner, the extractor, the identity gate and the verdict rules. Pure functions."""
import re

_WS = re.compile(r"\s+")


def normalize_value(value: str) -> str:
    """Collapse spaces, lower-case, drop a trailing full stop. '1.5 %' and '1.5%' differ; 'Active.' and 'active' do not."""
    return _WS.sub(" ", value).strip().casefold().rstrip(".")


def squash(text: str) -> str:
    """Spacing and case ignored. A quote is on a page when its squashed form is inside the squashed page."""
    return _WS.sub(" ", text).strip().casefold()


def squash_all(text: str) -> str:
    """Every space removed too, so 'Nimbus Pay' and 'NimbusPay' compare equal (used by the identity gate)."""
    return _WS.sub("", text).casefold()
