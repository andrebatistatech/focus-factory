"""Measures a public API that the project does not know yet (spec 005). No AI here.

The address is typed by a person and the answer comes from strangers: only public http(s)
addresses are reached, size and time are limited, and nothing of the answer is executed.
"""

import http.client
import ipaddress
import json
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path
from urllib.parse import urlsplit

MAX_BYTES = 5 * 1024 * 1024
TIMEOUT = 30
SAMPLE_RECORDS = 100
MAX_FIELDS = 200
EXAMPLE_CHARS = 40
NAME = re.compile(r"[a-z0-9][a-z0-9\-]*")
PAGING = re.compile(r"next|page|pagina|offset|total|cursor|link", re.I)
TYPES = {bool: "logico", int: "inteiro", float: "decimal", str: "texto", list: "lista",
         dict: "objeto"}


class Refused(Exception):
    pass


def is_public(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    address = getattr(address, "ipv4_mapped", None) or address
    return address.is_global and not address.is_multicast


def _connect(host: str, port: int, timeout: float, allowed) -> socket.socket:
    """Resolves, checks and connects to the checked address, so a second lookup cannot change it."""
    found = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    for *_, where in found:
        if not allowed(ipaddress.ip_address(where[0])):
            raise Refused(f"not a public address: {host} is {where[0]}")
    return socket.create_connection((found[0][4][0], port), timeout)


def _opener(allowed) -> urllib.request.OpenerDirector:
    class Plain(http.client.HTTPConnection):
        def connect(self):
            self.sock = _connect(self.host, self.port, self.timeout, allowed)

    class Secure(http.client.HTTPSConnection):
        def connect(self):
            raw = _connect(self.host, self.port, self.timeout, allowed)
            self.sock = ssl.create_default_context().wrap_socket(raw, server_hostname=self.host)

    class Http(urllib.request.HTTPHandler):
        def http_open(self, request):
            return self.do_open(Plain, request)

    class Https(urllib.request.HTTPSHandler):
        def https_open(self, request):
            return self.do_open(Secure, request)

    # Built by hand: no proxy, no ftp, no file. Redirects go through the same checked connections.
    opener = urllib.request.OpenerDirector()
    for handler in (Http(), Https(), urllib.request.HTTPRedirectHandler(),
                    urllib.request.HTTPDefaultErrorHandler(),
                    urllib.request.HTTPErrorProcessor()):
        opener.add_handler(handler)
    return opener


def _check_url(url: str) -> None:
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise Refused(f"only http and https addresses: {url}")
    if parts.username or parts.password:
        raise Refused("no user or password in the address")


def fetch(url: str, allowed=is_public) -> tuple[bytes, dict]:
    _check_url(url)
    request = urllib.request.Request(
        url, headers={"User-Agent": "focus-factory", "Accept": "application/json"})
    deadline = time.monotonic() + TIMEOUT
    body = bytearray()
    try:
        with _opener(allowed).open(request, timeout=TIMEOUT) as answer:
            headers = {name.lower(): value for name, value in answer.headers.items()}
            # Some servers compress without being asked.
            unzip = (zlib.decompressobj(16 + zlib.MAX_WBITS)
                     if headers.get("content-encoding") == "gzip" else None)
            while chunk := answer.read(64 * 1024):
                if unzip:
                    chunk = unzip.decompress(chunk, MAX_BYTES + 1 - len(body))
                body += chunk
                if len(body) > MAX_BYTES:
                    raise Refused(f"the answer is larger than {MAX_BYTES} bytes")
                if time.monotonic() > deadline:
                    raise Refused(f"the answer took more than {TIMEOUT} s")
    except (urllib.error.URLError, OSError, http.client.HTTPException, zlib.error) as error:
        raise Refused(f"could not read the address: {error}") from error
    return bytes(body), headers


def _flatten(record, prefix="") -> dict:
    if not isinstance(record, dict):
        return {prefix or "valor": record}
    found = {}
    for name, value in record.items():
        path = f"{prefix}.{name}" if prefix else str(name)
        if isinstance(value, dict) and value:
            found.update(_flatten(value, path))
        else:
            found[path] = value
    return found


def describe(records: list) -> dict:
    rows = [_flatten(record) for record in records]
    names = list(dict.fromkeys(name for row in rows for name in row))
    # A null where the others have an object is a gap in its fields, not one more field.
    names = [name for name in names
             if any(row.get(name) not in (None, {}) for row in rows)
             or not any(other.startswith(f"{name}.") for other in names)]
    fields = []
    for name in names[:MAX_FIELDS]:
        values = [row.get(name) for row in rows]
        filled = [v for v in values if v not in (None, "", [], {})]
        texts = [json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
                 for v in filled]
        distinct = list(dict.fromkeys(texts))
        fields.append({
            "campo": name[:80],
            "tipos": sorted({TYPES[type(v)] for v in filled}),
            "vazios": len(values) - len(filled),
            "distintos": len(distinct),
            "exemplos": [text[:EXAMPLE_CHARS] for text in distinct[:3]],
            "chave_candidata": len(rows) > 1 and len(distinct) == len(rows)
            and all(type(v) in (int, str) for v in filled),
        })
    return {"campos": fields, "campos_omitidos": max(0, len(names) - MAX_FIELDS)}


def _records(payload) -> tuple[str, list]:
    """The list of records: the answer itself, or the longest list of objects inside it."""
    if isinstance(payload, list):
        return "", payload
    if isinstance(payload, dict):
        lists = [(len(v), k) for k, v in payload.items()
                 if isinstance(v, list) and v and isinstance(v[0], dict)]
        if lists:
            key = max(lists)[1]
            return key, payload[key]
    return "", [payload]


def build(payload, headers: dict) -> dict:
    path, records = _records(payload)
    paging = [k for k in payload if PAGING.search(k) and k != path] \
        if isinstance(payload, dict) else []
    if 'rel="next"' in headers.get("link", ""):
        paging.append("cabeçalho Link")
    return {"formato": "json", "registros": len(records), "caminho_dos_registros": path,
            "paginacao": paging, **describe(records)}


def _pick(records: list) -> list:
    """The first records, plus the first one with each empty field: tests must see the gaps."""
    rows = [_flatten(record) for record in records]
    names = list(dict.fromkeys(name for row in rows for name in row))[:MAX_FIELDS]
    gaps = []
    for name in names:
        gap = next((i for i, row in enumerate(rows) if row.get(name) in (None, "", [], {})), None)
        if gap is not None:
            gaps.append(gap)
    chosen = list(dict.fromkeys(gaps))[:SAMPLE_RECORDS]
    for index in range(len(records)):
        if len(chosen) >= SAMPLE_RECORDS:
            break
        if index not in chosen:
            chosen.append(index)
    return [records[i] for i in sorted(chosen)]


def _sample(payload, path: str):
    if isinstance(payload, list):
        return _pick(payload)
    if path:
        return {**payload, path: _pick(payload[path])}
    return payload


def run(name: str, url: str, out: Path, allowed=is_public) -> dict:
    """Writes out/planos/<name>/perfil.json and out/fixtures/<name>/amostra.json, or nothing."""
    if not NAME.fullmatch(name):
        raise Refused(f"the name must be lower case letters, digits and '-': {name!r}")
    body, headers = fetch(url, allowed)
    try:
        payload = json.loads(body)
    except (ValueError, RecursionError) as error:
        raise Refused(f"the answer is not JSON: {error}") from error
    result = {"url": url, "bytes": len(body), **build(payload, headers)}
    result["registros_na_amostra"] = min(result["registros"], SAMPLE_RECORDS)
    for file, content in (
        (out / "planos" / name / "perfil.json", result),
        (out / "fixtures" / name / "amostra.json",
         _sample(payload, result["caminho_dos_registros"])),
    ):
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(content, ensure_ascii=False, indent=1) + "\n",
                        encoding="utf-8")
    return result


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: python -m factory.profile <name> <url> <out>", file=sys.stderr)
        return 2
    try:
        result = run(argv[0], argv[1], Path(argv[2]))
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return 1
    keys = [f["campo"] for f in result["campos"] if f["chave_candidata"]]
    print(f"records: {result['registros']}  fields: {len(result['campos'])}  "
          f"bytes: {result['bytes']}")
    print(f"candidate keys: {', '.join(keys) or 'none'}")
    print(f"paging: {', '.join(result['paginacao']) or 'none seen'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
