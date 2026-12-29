"""Acceptance criteria CA-01, CA-02 and CA-03 of spec 001. No test touches the network."""

import json
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import unquote

import pytest

from focus_factory.ingest import IngestError, Request, http_get, ingest
from focus_factory.sources import all_requests

FIXTURES = Path(__file__).parent / "fixtures"
EXPECTATIONS = (FIXTURES / "olinda_ipca_2024.json").read_bytes()
SERIES = (FIXTURES / "sgs_13522_2024.json").read_bytes()
NOW = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)

REQUESTS = [
    Request("olinda", "ipca_2024", "https://example.test/olinda"),
    Request("sgs", "13522", "https://example.test/sgs"),
]
BODIES = {REQUESTS[0].url: EXPECTATIONS, REQUESTS[1].url: SERIES}


class FakeApi:
    def __init__(self, bodies=BODIES):
        self.bodies = dict(bodies)
        self.calls = []

    def __call__(self, url):
        self.calls.append(url)
        body = self.bodies[url]
        if isinstance(body, Exception):
            raise body
        return body


def NO_WAIT(seconds):
    pass


def run(raw, api, **options):
    return ingest(REQUESTS, raw, fetch=api, now=lambda: NOW, sleep=NO_WAIT, **options)


def files(raw):
    return sorted(p.relative_to(raw).as_posix() for p in raw.rglob("*") if p.is_file())


# CA-01
def test_stores_the_response_byte_for_byte_with_url_and_time(tmp_path):
    run(tmp_path, FakeApi())

    assert (tmp_path / "olinda" / "ipca_2024.json").read_bytes() == EXPECTATIONS
    meta = json.loads((tmp_path / "olinda" / "ipca_2024.meta.json").read_text("utf-8"))
    assert meta["url"] == REQUESTS[0].url
    assert meta["collected_at"] == "2026-12-29T12:00:00+00:00"
    assert meta["bytes"] == len(EXPECTATIONS)


# CA-02
def test_second_run_downloads_nothing_and_adds_no_file(tmp_path):
    run(tmp_path, FakeApi())
    first = files(tmp_path)

    api = FakeApi()
    result = run(tmp_path, api)

    assert api.calls == []
    assert files(tmp_path) == first
    assert (result.downloaded, result.skipped) == (0, 2)


# CA-02
def test_damaged_file_is_downloaded_again(tmp_path):
    run(tmp_path, FakeApi())
    (tmp_path / "sgs" / "13522.json").write_bytes(b"[]")

    result = run(tmp_path, FakeApi())

    assert (tmp_path / "sgs" / "13522.json").read_bytes() == SERIES
    assert (result.downloaded, result.skipped) == (1, 1)


def test_refresh_downloads_again(tmp_path):
    run(tmp_path, FakeApi())
    api = FakeApi()

    run(tmp_path, api, refresh=True)

    assert len(api.calls) == 2


# CA-03
@pytest.mark.parametrize(
    "bad_response",
    [
        TimeoutError("timed out"),
        b"<html>maintenance</html>",
        b'{"error": "window too large"}',
        b"[]",
    ],
    ids=["timeout", "not-json", "error-payload", "empty"],
)
def test_failure_names_the_request_and_leaves_no_partial_file(tmp_path, bad_response):
    api = FakeApi({**BODIES, REQUESTS[1].url: bad_response})

    with pytest.raises(IngestError, match=r"sgs/13522.*https://example\.test/sgs"):
        run(tmp_path, api)

    assert files(tmp_path) == ["olinda/ipca_2024.json", "olinda/ipca_2024.meta.json"]


# CA-03: a truncated answer is a failure, not a smaller dataset.
def test_response_that_hits_the_row_limit_is_rejected(tmp_path):
    request = Request("olinda", "ipca_2024", REQUESTS[0].url, row_limit=4)

    with pytest.raises(IngestError, match="row limit"):
        ingest([request], tmp_path, fetch=FakeApi(), now=lambda: NOW, sleep=NO_WAIT)

    assert files(tmp_path) == []


def test_requests_cover_the_spec():
    requests = all_requests()
    names = [f"{r.source}/{r.name}" for r in requests]
    olinda = [n for n in names if n.startswith("olinda/")]

    assert len(names) == len(set(names))
    assert len(olinda) == 25 + 25 + 5  # IPCA and Selic 2001-2025, exchange rate 2021-2025
    assert "olinda/cambio_2021" in names and "olinda/cambio_2020" not in names
    assert {n.split("/")[1].split("_")[0] for n in names if n.startswith("sgs/")} == {
        "13522", "433", "432", "3698", "1",
    }


# The daily series refuse windows longer than 10 years, and nothing may go past the cut-off date.
def test_series_windows_are_short_and_end_at_the_cutoff():
    for request in (r for r in all_requests() if r.source == "sgs"):
        url = unquote(request.url)
        start, end = (
            date(int(d[6:]), int(d[3:5]), int(d[:2]))
            for d in (url.split("dataInicial=")[1][:10], url.split("dataFinal=")[1][:10])
        )
        assert end <= date(2025, 12, 31)
        assert (end - start).days < 3653


@pytest.mark.parametrize("status, calls", [(503, 3), (406, 1)])
def test_retries_server_errors_but_not_bad_requests(monkeypatch, status, calls):
    seen = []

    def urlopen(request, timeout):
        seen.append(request.full_url)
        raise urllib.error.HTTPError(request.full_url, status, "nope", None, None)

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)

    with pytest.raises(urllib.error.HTTPError):
        http_get("https://example.test/x", sleep=lambda seconds: None)

    assert len(seen) == calls


# The real API once answered 200 with something that was not JSON, and worked right after.
def test_a_bad_answer_is_asked_again(tmp_path):
    answers = iter([b"<html>oops</html>", SERIES])

    result = ingest(
        [REQUESTS[1]], tmp_path, fetch=lambda url: next(answers), now=lambda: NOW, sleep=NO_WAIT
    )

    assert result.downloaded == 1
    assert (tmp_path / "sgs" / "13522.json").read_bytes() == SERIES
