"""P2. SSRF guard: a non-public address is refused before any request. Runs offline: the resolver is a fake."""
import asyncio

import pytest

from app.security.ssrf import UnsafeURL, check_url, is_public


async def _resolves_to(addresses: list[str]):
    async def resolve(host: str) -> list[str]:
        return addresses

    return resolve


@pytest.mark.parametrize("url", [
    "http://127.0.0.1/admin",
    "http://169.254.169.254/latest/meta-data/",
    "http://10.0.0.5/x",
    "http://192.168.1.1/x",
    "http://[::1]/x",
    "http://[::ffff:10.0.0.1]/x",
    "file:///etc/passwd",
])
def test_private_and_local_addresses_are_refused(url):
    with pytest.raises(UnsafeURL):
        asyncio.run(check_url(url))


def test_a_hostname_that_resolves_to_a_private_address_is_refused():
    resolve = asyncio.run(_resolves_to(["10.1.2.3"]))
    with pytest.raises(UnsafeURL):
        asyncio.run(check_url("https://registry.regulator.example/x", resolve))


def test_a_hostname_with_any_private_address_is_refused():
    resolve = asyncio.run(_resolves_to(["93.184.216.34", "192.168.0.9"]))
    with pytest.raises(UnsafeURL):
        asyncio.run(check_url("https://registry.regulator.example/x", resolve))


def test_a_public_address_passes():
    resolve = asyncio.run(_resolves_to(["93.184.216.34"]))
    asyncio.run(check_url("https://registry.regulator.example/x", resolve))


def test_is_public_reads_the_ipv4_mapped_form():
    assert not is_public("::ffff:10.0.0.1")
    assert is_public("93.184.216.34")
