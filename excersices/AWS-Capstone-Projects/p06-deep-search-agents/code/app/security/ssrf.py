"""SSRF guard. Before the fetch tool requests a URL, its host is resolved and every address must be public.
Private, loopback, link-local (including the cloud metadata address 169.254.169.254), multicast and reserved addresses are refused.
check_url returns the address it checked. The fetch tool connects to that address, so a second DNS answer cannot
change the target (DNS pinning, ADR-011). URLs with credentials are refused."""
import asyncio
import ipaddress
import socket
from collections.abc import Awaitable, Callable
from urllib.parse import urlsplit

Resolver = Callable[[str], Awaitable[list[str]]]


class UnsafeURL(PermissionError):
    """The URL points at a non-public address, or is not an http(s) URL with a host. The request is never sent."""


def is_ip_literal(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return False
    return True


def is_public(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address)
    except ValueError as exc:
        raise UnsafeURL("address is not an IP literal") from exc
    if ip.version == 6 and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified)


async def resolve_host(host: str) -> list[str]:
    infos = await asyncio.to_thread(socket.getaddrinfo, host, None)
    return sorted({info[4][0] for info in infos})


async def check_url(url: str, resolve: Resolver = resolve_host) -> str:
    """Refuse the URL unless every address its host resolves to is public. Returns the first checked address."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise UnsafeURL("only http and https URLs with a host are allowed")
    if parts.username or parts.password:
        raise UnsafeURL("URLs with credentials are not allowed")
    host = parts.hostname
    addresses = [str(ipaddress.ip_address(host))] if is_ip_literal(host) else await resolve(host)
    if not addresses:
        raise UnsafeURL("host did not resolve")
    for address in addresses:
        if not is_public(address):
            raise UnsafeURL("host resolves to a non-public address")
    return addresses[0]
