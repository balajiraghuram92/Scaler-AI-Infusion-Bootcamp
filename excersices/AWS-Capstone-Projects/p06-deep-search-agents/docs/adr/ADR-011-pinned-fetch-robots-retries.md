# ADR-011: Fetch connects to the checked address, follows redirects by hand, honours robots.txt and retries transient errors

- **Status:** Accepted, 27 Nov 2026 (open-items pass). Offline tests use `httpx.MockTransport`; the TLS behaviour of the pinned connection is not run against a live site.
- **Context:** ADR-008 checked the host once, then let the client resolve it again for the connection (DNS rebinding), and let the client follow redirects with a request hook. The course's Module 8 also asks for robots.txt, rate limits and retries.
- **Options:**
  - (a) Keep the hook and accept rebinding.
  - (b) Resolve once and connect to the IP, with the `Host` header and the TLS name kept.
  - (c) A DNS-level control outside the app (a resolver that refuses private answers).
- **Decision:** (b). `check_url` returns the address it checked. `HttpxFetchTool._pinned_get` connects to that address, sets `Host` and the `sni_hostname` extension for a hostname, and `_follow` repeats the check for each redirect hop (at most three). robots.txt is read once per origin, a 404 allows and any other failure denies. `tools/retry.py` retries timeouts, network errors and the statuses 429, 502, 503 and 504, three attempts with 0.5 s and 1 s waits. A URL with credentials is refused.
- **Why:** The guard and the connection now use the same address, so a second DNS answer cannot change the target. Redirect hops cannot escape the check. Reading robots.txt first costs one request per origin per run.
- **Consequences:** The `sni_hostname` extension relies on httpcore's TLS handling and is not yet checked against a live HTTPS site (DESIGN section 12, item 1). The per-host delay is not built (item 9). Option (c) would stop rebinding for the whole host, outside the app, and is still worth a decision.
- **Tests:** `tests/test_fetch_pinning.py` (nine tests: pinning, a private name, credentials, a private redirect, a public redirect, the redirect limit, robots before the page, a missing robots file, robots rules) and `tests/test_fetch_retry.py` (five tests: retries, a 404, the retry limit, Last-Modified, a non-transient error).
- **Revisit when:** the first live HTTPS run fails the TLS check, or a site needs a per-host delay.
