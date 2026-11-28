"""P11. Fetch hardening, part 1, offline: the connection goes to the address the guard checked (DNS pinning), every redirect hop
is checked, credentials are refused, and robots.txt is honoured before a page is requested. See fetch_fakes.py for the fake web."""
import asyncio

import httpx
import pytest

from app.security.robots import RobotsDisallowed, is_allowed, parse_robots
from app.security.ssrf import UnsafeURL, check_url
from app.tools.fetch import TooManyHops
from tests.fetch_fakes import PUBLIC, ROBOTS_OK, TEXT, fetch, make_tool, site


def test_the_connection_goes_to_the_checked_address_and_keeps_the_hostname():
    seen: list[httpx.Request] = []

    async def resolve(host: str) -> list[str]:
        return [PUBLIC]

    pages = {"/robots.txt": (200, {}, ROBOTS_OK), "/about": (200, {"content-type": "text/html"}, "<p>About NimbusPay.</p>")}
    page = fetch(make_tool(site(pages, seen), resolve=resolve), "https://nimbuspay.example/about")
    request = next(r for r in seen if r.url.path == "/about")
    assert request.url.host == PUBLIC
    assert request.headers["host"] == "nimbuspay.example"
    assert page.text == "About NimbusPay."
    assert page.domain == "nimbuspay.example"


def test_a_hostname_that_resolves_to_a_private_address_is_never_requested():
    seen: list[httpx.Request] = []

    async def resolve(host: str) -> list[str]:
        return ["10.0.0.5"]

    with pytest.raises(UnsafeURL):
        fetch(make_tool(site({}, seen), resolve=resolve), "https://nimbuspay.example/about")
    assert seen == []


def test_credentials_in_a_url_are_refused():
    with pytest.raises(UnsafeURL):
        asyncio.run(check_url(f"https://user:secret@{PUBLIC}/x"))


def test_a_redirect_to_a_private_address_is_refused_on_that_hop():
    seen: list[httpx.Request] = []
    pages = {"/robots.txt": (200, {}, ROBOTS_OK), "/start": (302, {"location": "http://127.0.0.1/admin"}, "")}
    with pytest.raises(UnsafeURL):
        fetch(make_tool(site(pages, seen)), f"http://{PUBLIC}/start")
    assert [r for r in seen if r.url.host == "127.0.0.1"] == []


def test_a_redirect_to_a_public_page_is_followed_and_the_final_url_is_recorded():
    pages = {
        "/robots.txt": (200, {}, ROBOTS_OK),
        "/old": (301, {"location": "/new"}, ""),
        "/new": (200, TEXT, "Fee 1.5%"),
    }
    page = fetch(make_tool(site(pages, [])), f"http://{PUBLIC}/old")
    assert page.url == f"http://{PUBLIC}/new"
    assert page.text == "Fee 1.5%"


def test_more_redirects_than_the_limit_are_refused():
    pages = {"/robots.txt": (200, {}, ROBOTS_OK), "/loop": (302, {"location": "/loop"}, "")}
    with pytest.raises(TooManyHops):
        fetch(make_tool(site(pages, [])), f"http://{PUBLIC}/loop")


def test_robots_txt_is_checked_before_the_page_is_requested():
    seen: list[httpx.Request] = []
    pages = {"/robots.txt": (200, {}, ROBOTS_OK), "/private/report": (200, TEXT, "secret")}
    with pytest.raises(RobotsDisallowed):
        fetch(make_tool(site(pages, seen)), f"http://{PUBLIC}/private/report")
    assert [r for r in seen if r.url.path == "/private/report"] == []


def test_a_missing_robots_file_means_no_rules():
    pages = {"/page": (200, TEXT, "ok")}
    assert fetch(make_tool(site(pages, [])), f"http://{PUBLIC}/page").text == "ok"


def test_robots_rules_apply_to_the_disallowed_path_only():
    parser = parse_robots(ROBOTS_OK)
    assert not is_allowed(parser, "https://nimbuspay.example/private/x")
    assert is_allowed(parser, "https://nimbuspay.example/about")
