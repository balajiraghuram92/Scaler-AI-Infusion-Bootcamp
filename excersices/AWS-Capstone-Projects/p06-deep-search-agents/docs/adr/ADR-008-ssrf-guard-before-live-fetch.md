# ADR-008: The SSRF guard is part of the fetch tool, in P2, before any live fetch

- **Status:** Accepted, 27 Nov 2026 (fix pass). Moves the guard from P8 to P2. Not yet run.
- **Context:** Search results are untrusted. A result can point at a private or metadata address (for example 169.254.169.254). The 26 Nov plan built the fetch tool in P2, ran the live fetch in P7, and added the guard in P8. That order let the live run reach internal hosts.
- **Options:**
  - (a) Guard at the end (26 Nov order).
  - (b) Guard in the fetch tool, before the first request, and on every redirect hop.
  - (c) Network egress policy only (out of the code).
- **Decision:** (b). `app/security/ssrf.py` resolves the host, refuses any non-public address, and refuses non-http(s) schemes. `app/tools/fetch.py` runs the check before the first request, and an httpx request hook runs it on every redirect. The guard is tested offline with a fake resolver.
- **Why:** The guard must exist before the first call that can reach a host. (c) is still advisable, but it is not part of the code we can test.
- **Consequences:**
  - DNS rebinding is not closed: the address is checked, then the connection is made, and the answer could change in between. DESIGN section 12 lists it as a known gap.
  - Every fetch resolves DNS once more, which adds a small delay.
- **Tests:** `tests/test_ssrf.py` (loopback, link-local, private, IPv4-mapped, scheme and hostname cases).
- **Revisit when:** the live run needs hosts that resolve through a proxy, or DNS rebinding is seen in practice.
