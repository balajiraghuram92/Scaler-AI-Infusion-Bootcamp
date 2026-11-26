"""Domain trust tiers from a config file. Tier 1 = regulator or primary register; tier 2 = established press; tier 3 = other."""
import json
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

VALID_TIERS = (1, 2, 3)


@dataclass(frozen=True)
class TrustConfig:
    public_suffixes: frozenset[str]
    tiers: dict[str, int]  # registrable domain -> tier
    default_tier: int

    def domain_of(self, url: str) -> str:
        return registrable_domain(url, self.public_suffixes)

    def tier_of(self, domain: str) -> int:
        return self.tiers.get(domain, self.default_tier)


def registrable_domain(url: str, public_suffixes: frozenset[str]) -> str:
    """The domain that counts as one independent source: the suffix plus one label.

    A small suffix list from the config, not the full public-suffix list (DESIGN.md section 4). Without a listed suffix, the last two labels are used.
    """
    host = (urlsplit(url).hostname or "").lower().removeprefix("www.")
    labels = host.split(".")
    longest = 0
    for suffix in public_suffixes:
        if host == suffix or host.endswith("." + suffix):
            longest = max(longest, suffix.count(".") + 1)
    take = longest + 1 if longest else 2
    return ".".join(labels[-take:])


def load_trust_config(path: Path) -> TrustConfig:
    """Read and check the tier file. A bad tier or a domain listed twice raises ValueError at start-up."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    tiers: dict[str, int] = {}
    for tier_name, domains in raw["tiers"].items():
        tier = int(tier_name)
        if tier not in VALID_TIERS:
            raise ValueError(f"tier must be 1, 2 or 3, got {tier_name!r}")
        for domain in domains:
            key = domain.lower()
            if key in tiers:
                raise ValueError(f"{key} is listed in more than one tier")
            tiers[key] = tier
    default_tier = int(raw.get("default_tier", 3))
    if default_tier not in VALID_TIERS:
        raise ValueError("default_tier must be 1, 2 or 3")
    suffixes = frozenset(s.lower() for s in raw.get("public_suffixes", []))
    return TrustConfig(public_suffixes=suffixes, tiers=tiers, default_tier=default_tier)
