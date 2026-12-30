"""Raw layer: store each API response exactly as received.

Each response becomes two files: `<name>.json` (the bytes) and `<name>.meta.json`
(where they came from and when). The meta file is written last, so it marks the pair
as complete: anything without a matching meta file is downloaded again.
"""

import hashlib
import json
import os
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from http.client import HTTPException
from pathlib import Path

TIMEOUT_SECONDS = 60
ATTEMPTS = 3


@dataclass(frozen=True)
class Request:
    source: str  # "olinda" or "sgs"
    name: str
    url: str
    row_limit: int | None = None


@dataclass(frozen=True)
class Result:
    downloaded: int
    skipped: int


class IngestError(Exception):
    pass


def http_get(url: str, sleep: Callable[[float], None] = time.sleep) -> bytes:
    """GET with retries for what may pass on its own: network trouble, 429 and 5xx."""
    request = urllib.request.Request(url, headers={"User-Agent": "focus-factory"})
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if (error.code < 500 and error.code != 429) or attempt == ATTEMPTS:
                raise
        except (OSError, HTTPException):
            if attempt == ATTEMPTS:
                raise
        sleep(2**attempt)
    raise AssertionError("unreachable")


def check(request: Request, body: bytes) -> None:
    """Refuse to store an answer that is not the data we asked for."""
    try:
        payload = json.loads(body.decode("utf-8-sig"))
    except ValueError as error:
        raise IngestError(f"response is not JSON: {body[:200]!r}") from error
    # Olinda wraps the rows in "value"; SGS returns the list itself.
    wrapped = request.source == "olinda" and isinstance(payload, dict)
    rows = payload.get("value") if wrapped else payload
    if not isinstance(rows, list) or not rows:
        raise IngestError(f"response has no rows: {body[:200]!r}")
    if request.row_limit and len(rows) >= request.row_limit:
        raise IngestError(f"response hit the row limit of {request.row_limit}; it may be truncated")


def write_atomically(path: Path, content: bytes) -> None:
    """Readers see the old file or the new one, never half of it."""
    handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(content)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def is_stored(request: Request, body_path: Path, meta_path: Path) -> bool:
    try:
        meta = json.loads(meta_path.read_text("utf-8"))
        digest = hashlib.sha256(body_path.read_bytes()).hexdigest()
        return meta["url"] == request.url and meta["sha256"] == digest
    except (OSError, ValueError, KeyError, TypeError):
        return False


def download(
    request: Request,
    fetch: Callable[[str], bytes],
    sleep: Callable[[float], None],
    log: Callable[[str], None],
) -> bytes:
    """Fetch and validate. `fetch` handles network errors; an invalid answer is asked again."""
    for attempt in range(1, ATTEMPTS + 1):
        body = fetch(request.url)
        try:
            check(request, body)
            return body
        except IngestError as error:
            if attempt == ATTEMPTS:
                raise
            log(f"{request.source}/{request.name}: {error}; trying again")
            sleep(2**attempt)
    raise AssertionError("unreachable")


def ingest(
    requests: Iterable[Request],
    raw_dir: Path,
    *,
    fetch: Callable[[str], bytes] = http_get,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    sleep: Callable[[float], None] = time.sleep,
    refresh: bool = False,
    log: Callable[[str], None] = lambda message: None,
) -> Result:
    downloaded = skipped = 0
    for request in requests:
        folder = raw_dir / request.source
        body_path = folder / f"{request.name}.json"
        meta_path = folder / f"{request.name}.meta.json"
        if not refresh and is_stored(request, body_path, meta_path):
            skipped += 1
            continue
        label = f"{request.source}/{request.name}"
        try:
            body = download(request, fetch, sleep, log)
        except (IngestError, OSError, HTTPException) as error:
            raise IngestError(f"{label} failed ({error}) at {request.url}") from error

        meta = {
            "url": request.url,
            "collected_at": now().isoformat(),
            "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
        }
        folder.mkdir(parents=True, exist_ok=True)
        write_atomically(body_path, body)
        write_atomically(meta_path, json.dumps(meta, indent=2).encode("utf-8"))
        downloaded += 1
        log(f"{label}: {len(body)} bytes")
    return Result(downloaded, skipped)
