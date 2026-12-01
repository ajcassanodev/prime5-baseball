"""curl-based JSON fetch (app/httpget.py) — subprocess mocked, no network.

Background (Dec 1, 2026): statsapi.mlb.com rejects HTTP/1.1 with 406,
so the app fetches through curl, which negotiates HTTP/2. These tests
pin the curl invocation and the error mapping.
"""
import subprocess
from types import SimpleNamespace

import pytest

from app import httpget as httpget_mod
from app import mlb as mlb_mod
from app import weather as wx_mod

URL = "https://statsapi.mlb.com/api/v1/schedule?sportId=1&date=2026-03-27"


def _ok_run(calls):
    def fake_run(argv, **kwargs):
        calls.append(argv)
        return SimpleNamespace(returncode=0, stdout=b'{"dates": []}', stderr=b"")
    return fake_run


def test_get_json_returns_parsed_dict_and_uses_curl(monkeypatch):
    calls = []
    monkeypatch.setattr(subprocess, "run", _ok_run(calls))
    assert httpget_mod.get_json(URL) == {"dates": []}
    argv = calls[0]
    assert argv[0] == "curl"
    assert "-f" in argv  # fail on HTTP 4xx/5xx
    assert URL in argv
    assert "User-Agent: prime5-baseball/0.1" in argv
    assert "Accept: application/json" in argv


def test_get_json_raises_on_nonzero_exit(monkeypatch):
    def fake_run(argv, **kwargs):
        return SimpleNamespace(returncode=22, stdout=b"", stderr=b"curl: (22) 406")
    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(httpget_mod.HttpGetError, match="curl exit 22"):
        httpget_mod.get_json(URL)


def test_get_json_raises_when_curl_missing(monkeypatch):
    def fake_run(argv, **kwargs):
        raise FileNotFoundError(2, "No such file or directory", "curl")
    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(httpget_mod.HttpGetError, match="curl is required"):
        httpget_mod.get_json(URL)


def test_get_json_raises_on_timeout(monkeypatch):
    def fake_run(argv, **kwargs):
        raise subprocess.TimeoutExpired(cmd=argv, timeout=20)
    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(httpget_mod.HttpGetError, match="timed out"):
        httpget_mod.get_json(URL)


def test_get_json_raises_on_bad_json(monkeypatch):
    def fake_run(argv, **kwargs):
        return SimpleNamespace(returncode=0, stdout=b"not json", stderr=b"")
    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(httpget_mod.HttpGetError, match="bad JSON"):
        httpget_mod.get_json(URL)


def test_mlb_get_json_wraps_as_mlb_error(monkeypatch):
    def boom(url, timeout=20):
        raise httpget_mod.HttpGetError("curl exit 22")
    monkeypatch.setattr(httpget_mod, "get_json", boom)
    with pytest.raises(mlb_mod.MlbError, match="MLB Stats API request failed"):
        mlb_mod._get_json(URL)


def test_weather_get_json_wraps_as_weather_error(monkeypatch):
    def boom(url, timeout=20):
        raise httpget_mod.HttpGetError("curl exit 22")
    monkeypatch.setattr(httpget_mod, "get_json", boom)
    with pytest.raises(wx_mod.WeatherError, match="Open-Meteo request failed"):
        wx_mod._get_json(URL)
