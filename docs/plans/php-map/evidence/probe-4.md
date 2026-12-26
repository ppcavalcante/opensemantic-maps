# Probe 4: GitHub zipball framing and rate limit (Gate 3)

2026-11-11, measured by the main agent with `curl` 8.x from this machine, unauthenticated, User-Agent `phpdeps-probe`. This answers the two unmeasured risks in evidence/repo-view-jsdeps.md for `tools/phpdeps.py` (C35).

## Commands and results

1. `curl -s https://api.github.com/rate_limit`: `core` limit 60, remaining 60.
2. `curl -sI https://api.github.com/repos/php-fig/log/zipball/3.0.0`: `HTTP/2 302`, `location: https://codeload.github.com/php-fig/log/legacy.zip/refs/tags/3.0.0`, `x-ratelimit-limit: 60`.
3. `curl -s --http1.1 -D - -o /dev/null https://codeload.github.com/php-fig/log/legacy.zip/refs/tags/3.0.0`: `HTTP/1.1 200 OK`, **`Transfer-Encoding: chunked`**, no `Content-Length`. Over HTTP/2 the response carries neither header (curl, `content-type: application/zip`).
4. `curl -s --http1.1 -D - -o /dev/null https://api.github.com/repos/php-fig/log/zipball/3.0.0`: `HTTP/1.1 302 Found`, `X-RateLimit-Remaining: 60`, `X-RateLimit-Used: 0`. After it, `rate_limit` still read `core 60 60 0`.

## Findings

- **Framing.** `codeload.github.com` serves zipballs chunked over HTTP/1.1, with no `Content-Length`. `jsdeps._get` refuses any response not framed by `Content-Length` (tools/jsdeps.py:132-136), so a copied `_get` would refuse every Cacti package. `phpdeps` must accept chunked framing on the `codeload.github.com` hop only, with the streamed size cap and sha256 check unchanged (`http.client` decodes chunked bodies).
- **Rate limit.** The `api.github.com` zipball redirect did not count against the unauthenticated core limit in this measurement (`used` stayed 0). This is a single observation, not a documented guarantee. Fetching Cacti's 62 packages is therefore not bounded by the 60/hour core limit as measured. If a 403 or 429 appears, the fetch fails closed, and nothing is replaced.

## Limits

One repository and one tag. The ref was a tag, not a 40-hex commit. Behaviour for the 40-hex refs C35 requires is assumed to be the same, and the tracer slice measures it on the real lock.
