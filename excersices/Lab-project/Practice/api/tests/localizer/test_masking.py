"""Masking: notranslate spans for MT, lossless round trip, and span-id parity on the way back."""

import pytest

from bots.localizer.masking import MaskParityError, mask, unmask
from bots.localizer.models import SourceString


def test_round_trip_restores_every_catalog_string(catalog: list[SourceString]) -> None:
    for source in catalog:
        masked, mapping = mask(source.text)
        assert unmask(masked, mapping) == source.text, source.key


def test_placeholder_is_wrapped_in_notranslate_span() -> None:
    masked, mapping = mask("Speed: {speed} km/h")
    assert mapping == {"m0": "{speed}"}
    assert '<span class="notranslate" id="m0">{speed}</span>' in masked
    assert masked.startswith("Speed: ")


def test_icu_structure_is_masked_but_branch_text_stays_translatable() -> None:
    masked, mapping = mask("{count, plural, one {# lap} other {# laps}} remaining")
    assert list(mapping.values()) == ["{count, plural,", "one {", "#", "}", "other {", "#", "}", "}"]
    # the words are plain text, so machine translation can still translate them
    assert " lap" in masked and " laps" in masked


def test_rich_text_tags_are_masked_and_stray_markup_is_escaped() -> None:
    masked, mapping = mask('<color=#FF0000>Sold out</color> & a < b')
    assert mapping["m0"] == "<color=#FF0000>"
    assert "&amp;" in masked and "&lt; b" in masked
    assert unmask(masked, mapping) == '<color=#FF0000>Sold out</color> & a < b'


def test_missing_span_id_raises_parity_error() -> None:
    masked, mapping = mask("Speed: {speed} km/h")
    broken = masked.replace('id="m0"', 'id="x9"')
    with pytest.raises(MaskParityError, match="missing"):
        unmask(broken, mapping)


def test_duplicated_span_id_raises_parity_error() -> None:
    _, mapping = mask("{a} and {b}")
    duplicated = '<span class="notranslate" id="m0">{a}</span> <span class="notranslate" id="m0">{a}</span>'
    with pytest.raises(MaskParityError, match="duplicated"):
        unmask(duplicated, mapping)
