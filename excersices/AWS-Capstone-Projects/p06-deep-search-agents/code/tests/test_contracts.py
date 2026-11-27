"""P0. Pydantic contracts reject what the model should not be able to send."""
import pytest
from pydantic import ValidationError

from app.schemas import CheckSpec, DiligencePlan, SearchHit


def test_check_spec_rejects_an_extra_field():
    with pytest.raises(ValidationError):
        CheckSpec(id="c1", key="ceo", description="Who runs NimbusPay today?", asserted_value="Rohit Mehra", extra="x")


def test_check_id_must_match_the_pattern():
    with pytest.raises(ValidationError):
        CheckSpec(id="check-1", key="ceo", description="Who runs NimbusPay today?", asserted_value="Rohit Mehra")


def test_plan_rejects_duplicate_ids():
    one = CheckSpec(id="c1", key="ceo", description="Who runs NimbusPay today?", asserted_value="Rohit Mehra")
    with pytest.raises(ValidationError):
        DiligencePlan(checks=[one, one])


def test_search_hit_url_must_be_http():
    with pytest.raises(ValidationError):
        SearchHit(url="ftp://files.example/x")
