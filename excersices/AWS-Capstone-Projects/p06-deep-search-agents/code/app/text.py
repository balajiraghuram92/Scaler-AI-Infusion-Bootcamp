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


VALUE_JACCARD = 0.8  # token overlap at or above this counts as the same value


def same_value(a: str, b: str) -> bool:
    """True when two claimed values are the same fact after normalising: equal, one token set holds the other (at least
    two tokens in the smaller one), or token Jaccard is at least VALUE_JACCARD. 'ananya rao' matches 'ananya rao ceo since
    january 2026'; 'series a' does not match 'series b'."""
    x, y = set(normalize_value(a).split()), set(normalize_value(b).split())
    if not x or not y:
        return normalize_value(a) == normalize_value(b)
    if x == y:
        return True
    small, big = sorted((x, y), key=len)
    if len(small) >= 2 and small <= big:
        return True
    return len(x & y) / len(x | y) >= VALUE_JACCARD


def cluster_values(values: list[str]) -> list[str]:
    """One representative per group of same values. Values are sorted first, so the result does not depend on the order
    the parallel workers finished in. The representative is the shortest member (then alphabetical)."""
    groups: list[list[str]] = []
    for value in sorted(set(values)):
        for group in groups:
            if same_value(value, group[0]):
                group.append(value)
                break
        else:
            groups.append([value])
    return [min(group, key=lambda v: (len(v), v)) for group in groups]
