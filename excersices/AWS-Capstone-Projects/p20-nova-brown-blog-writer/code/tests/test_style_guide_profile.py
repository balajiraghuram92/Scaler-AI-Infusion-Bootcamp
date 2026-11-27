"""style_guide.md is read as a seventh profile when it is in PROFILES_DIR (27 Nov pass). Offline."""

from __future__ import annotations

import pytest

from app.config import REQUIRED_PROFILES, load_profiles, profiles_block
from tests.fakes import FIXTURES


def test_style_guide_in_the_profiles_folder_is_loaded_and_wrapped_as_a_profile():
    profiles = load_profiles(str(FIXTURES / "profiles"))
    assert "style_guide" in profiles
    assert '<profile name="style_guide">' in profiles_block(profiles)


def test_folder_without_style_guide_still_loads_the_six_required_profiles(tmp_path):
    for name in REQUIRED_PROFILES:
        (tmp_path / f"{name}.md").write_text(f"# {name}\n", encoding="utf-8")
    profiles = load_profiles(str(tmp_path))
    assert set(profiles) == set(REQUIRED_PROFILES)


def test_missing_required_profile_still_fails_fast(tmp_path):
    with pytest.raises(ValueError, match="Missing profile file"):
        load_profiles(str(tmp_path))
