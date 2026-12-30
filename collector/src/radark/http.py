import math
import time
from collections.abc import Callable
from typing import Any

import httpx

USER_AGENT = "RadarK/0.1 (+https://github.com/JuliaRamalhoB/radarK)"
BACKOFFS = (2, 6)
MAX_RETRY_AFTER = 30


class SourceError(Exception):
    pass


def make_client() -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        timeout=20.0,
        follow_redirects=True,
    )


def _retry_after(resp: httpx.Response, default: float) -> float:
    value = resp.headers.get("Retry-After")
    if value:
        try:
            seconds = float(value)
        except ValueError:
            return default
        if math.isfinite(seconds):
            return min(max(seconds, 0.0), MAX_RETRY_AFTER)
    return default


def _get(
    client: httpx.Client,
    url: str,
    parse: Callable[[httpx.Response], Any],
    params: dict | None,
    timeout: float | None,
) -> Any:
    last = "unknown error"
    for attempt in range(len(BACKOFFS) + 1):
        delay = BACKOFFS[attempt] if attempt < len(BACKOFFS) else None
        try:
            kwargs = {} if timeout is None else {"timeout": timeout}
            resp = client.get(url, params=params, **kwargs)
        except httpx.TimeoutException as e:
            last = f"timeout: {e}"
        except httpx.TransportError as e:
            last = f"transport error: {e}"
        else:
            if resp.status_code == 429 or resp.status_code >= 500:
                last = f"HTTP {resp.status_code}"
                if delay is not None:
                    delay = _retry_after(resp, delay)
            else:
                try:
                    resp.raise_for_status()
                    return parse(resp)
                except (httpx.HTTPStatusError, ValueError) as e:
                    raise SourceError(f"{url}: {e}") from e
        if delay is None:
            break
        time.sleep(delay)
    raise SourceError(f"{url}: {last}")


def get_json(
    client: httpx.Client, url: str, params: dict | None = None, timeout: float | None = None
) -> Any:
    return _get(client, url, lambda resp: resp.json(), params, timeout)


def get_text(client: httpx.Client, url: str, timeout: float | None = None) -> str:
    return _get(client, url, lambda resp: resp.text, None, timeout)
