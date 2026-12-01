"""HTTP JSON fetch via curl (Dec 1, 2026).

Why curl and not urllib: statsapi.mlb.com rejects HTTP/1.1 with
406 Not Acceptable (verified Dec 1, 2026 from the server — plain curl
returns 200, `curl --http1.1` returns 406, and every Python urllib
variant returns 406). Python's stdlib cannot speak HTTP/2, but curl
negotiates it via ALPN, so fetch through curl. The same helper serves
Open-Meteo (app/weather.py) so no fetch in the app depends on urllib's
HTTP/1.1-only stack.

curl is present on the server and in the sandbox; a missing binary
raises a clear HttpGetError instead of failing silently.
"""
import json
import subprocess

USER_AGENT = "prime5-baseball/0.1"


class HttpGetError(Exception):
    """Raised when the curl fetch fails (network, HTTP error, bad JSON)."""


def get_json(url: str, timeout: int = 20) -> dict:
    """GET a URL as JSON. -f makes curl fail on HTTP 4xx/5xx."""
    try:
        proc = subprocess.run(
            ["curl", "-sS", "-f", "-m", str(timeout),
             "-H", f"User-Agent: {USER_AGENT}",
             "-H", "Accept: application/json",
             url],
            capture_output=True, timeout=timeout + 5)
    except FileNotFoundError as exc:
        raise HttpGetError(
            f"curl is required to fetch {url} but was not found: {exc}") from exc
    except subprocess.TimeoutExpired as exc:
        raise HttpGetError(
            f"request timed out after {timeout}s: {url}") from exc
    except OSError as exc:
        raise HttpGetError(f"curl failed for {url}: {exc}") from exc
    if proc.returncode != 0:
        err = proc.stderr.decode(errors="replace").strip()
        raise HttpGetError(f"curl exit {proc.returncode} for {url}: {err}")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise HttpGetError(f"bad JSON from {url}: {exc}") from exc
