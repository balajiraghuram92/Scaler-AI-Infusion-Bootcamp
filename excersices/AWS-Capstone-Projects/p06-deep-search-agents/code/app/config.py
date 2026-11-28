"""Settings from environment variables. Bad values raise ValueError at start-up, not halfway through a run."""
import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

from app.budget import Budget

load_dotenv(override=True)

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"
DEFAULT_TRUST_CONFIG = CONFIG_DIR / "domain_tiers.json"
DEFAULT_ENTITY = CONFIG_DIR / "entity.json"
DEFAULT_HALF_LIVES = CONFIG_DIR / "fields.json"
DEFAULT_MEMORY = Path("runs") / "memory.sqlite3"


def _raw(name: str) -> str:
    return (os.getenv(name) or "").strip()


def _int_env(name: str, default: int) -> int:
    raw = _raw(name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a whole number, got {raw!r}") from exc


def _float_env(name: str, default: float) -> float:
    raw = _raw(name)
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number, got {raw!r}") from exc


def budget_from_env() -> Budget:
    return Budget(
        max_searches=_int_env("DILIGENCE_MAX_SEARCHES", 10),
        max_pages=_int_env("DILIGENCE_MAX_PAGES", 40),
        timeout_s=_float_env("DILIGENCE_TIMEOUT_S", 90.0),
        max_tokens=_int_env("DILIGENCE_MAX_TOKENS", 200_000),
        max_rounds=_int_env("DILIGENCE_MAX_ROUNDS", 2),
        max_usd=_float_env("DILIGENCE_MAX_USD", 0.0),
    )


def usd_per_mtok_from_env() -> float:
    """Price per million tokens, used only for the cost line in the report. 0 means not priced."""
    return _float_env("DILIGENCE_USD_PER_MTOK", 0.0)


def as_of_from_env() -> date:
    raw = _raw("DILIGENCE_AS_OF")
    if not raw:
        return date.today()
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"DILIGENCE_AS_OF must be YYYY-MM-DD, got {raw!r}") from exc


def _path_env(name: str, default: Path) -> Path:
    raw = _raw(name)
    return Path(raw) if raw else default


def host_gap_from_env() -> float:
    """Seconds between two requests to one host. 0 turns politeness off."""
    return _float_env("DILIGENCE_HOST_GAP_S", 1.0)


def memory_path_from_env() -> Path:
    return _path_env("DILIGENCE_MEMORY_PATH", DEFAULT_MEMORY)


def user_id_from_env() -> str | None:
    """The caller's user id for cross-run memory. Unset means no memory is read or written."""
    return _raw("DILIGENCE_USER_ID") or None


def trust_config_path_from_env() -> Path:
    return _path_env("DILIGENCE_TRUST_CONFIG", DEFAULT_TRUST_CONFIG)


def entity_path_from_env() -> Path:
    return _path_env("DILIGENCE_ENTITY", DEFAULT_ENTITY)


def half_lives_path_from_env() -> Path:
    return _path_env("DILIGENCE_HALF_LIVES", DEFAULT_HALF_LIVES)


def load_entity(path: Path) -> "EntityAnchor":
    """Read the company profile. Keys that start with an underscore are notes and are ignored."""
    import json

    from app.schemas import EntityAnchor

    raw = json.loads(path.read_text(encoding="utf-8"))
    return EntityAnchor.model_validate({k: v for k, v in raw.items() if not k.startswith("_")})
