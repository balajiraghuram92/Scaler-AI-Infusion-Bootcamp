"""Page routing: text pages are read directly, image-only pages are OCR'd, and VLM escalation is decided from OCR output."""

from app.ingest.page_route import PageRoute, needs_vlm, route_page


def test_a_page_with_a_text_layer_is_read_directly() -> None:
    assert route_page(text_chars=400, has_image=False) is PageRoute.TEXT
    assert route_page(text_chars=400, has_image=True) is PageRoute.TEXT


def test_a_near_empty_page_with_an_image_is_ocrd() -> None:
    assert route_page(text_chars=0, has_image=True) is PageRoute.OCR_PAGE


def test_a_near_empty_page_without_an_image_has_no_content() -> None:
    assert route_page(text_chars=10, has_image=False) is PageRoute.NO_CONTENT


def test_good_ocr_output_stays_on_the_cheap_path() -> None:
    assert needs_vlm("The warranty covers zips, seams and buckles for two years.") is False


def test_short_or_symbol_heavy_ocr_output_escalates_to_a_vlm() -> None:
    assert needs_vlm("ok") is True
    assert needs_vlm("#@! %%& *** ~~~ ### ;;; 12 34 56 78 90 aa") is True
