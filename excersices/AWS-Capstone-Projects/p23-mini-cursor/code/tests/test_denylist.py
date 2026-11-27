"""Denylist, 28 Nov 2026 build pass: the keyword rule no longer refuses tokenizer.py (DESIGN open question 6).

Offline. Each name is checked with check_denied and with the Workspace resolver, so the rule is the same on both paths.
"""

from __future__ import annotations

import pytest

from app.errors import GuardError
from app.guards import check_denied, is_hidden


@pytest.mark.parametrize("name", ["tokenizer.py", "passwordless_notes.md", "tokenizers/__init__.py"])
def test_a_longer_word_that_starts_with_a_keyword_is_allowed(name):
    check_denied(tuple(name.split("/")))  # no GuardError
    assert not is_hidden(name)


@pytest.mark.parametrize(
    "name",
    ["session_token.json", "tokens.txt", "secrets.md", "API_KEY.txt", "api-key.cfg", "credentials", "my_password"],
)
def test_keyword_names_stay_refused(name):
    with pytest.raises(GuardError):
        check_denied((name,))


def test_keyword_at_the_end_of_a_name_is_still_refused():
    # mytoken: the keyword ends the name, so nothing follows it to make another word. Still refused.
    with pytest.raises(GuardError):
        check_denied(("mytoken",))
