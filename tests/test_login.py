"""Sign-in page against a fake Garmin. Run: pytest tests"""

import os
import sys
from pathlib import Path

import pytest
from garminconnect import GarminConnectAuthenticationError
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parents[1] / "garmin-mcp"))
import run  # noqa: E402


class FakeServer:
    def __init__(self):
        self.calls = []

    def start(self):
        self.calls.append("start")

    def stop(self):
        self.calls.append("stop")

    def status(self):
        return "ready" if "start" in self.calls else "failed"


class FakeGarmin:
    mfa = True
    tokens_work = True

    def __init__(self, **_):
        self.client = self

    def login(self, *args, return_on_mfa=False):
        if not return_on_mfa:  # verification of saved tokens
            if not self.tokens_work:
                raise GarminConnectAuthenticationError("no")
            return None, None
        if args[1] != "right":
            raise GarminConnectAuthenticationError("secret-in-error")
        return ("needs_mfa" if self.mfa else None), None

    def resume_login(self, _state, code):
        if code != "123456":
            raise GarminConnectAuthenticationError("bad code")
        return None, None

    def dump(self, path):
        Path(path, "garmin_tokens.json").write_text("new")


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "TOKEN_DIR", str(tmp_path / "tokens"))
    monkeypatch.setattr(run, "Garmin", FakeGarmin)
    server = FakeServer()
    client = TestClient(run.build_app(server), client=(run.INGRESS_PROXY, 1))
    return client, server, tmp_path / "tokens" / "garmin_tokens.json"


def test_login_with_code(setup):
    client, server, tokens = setup
    page = client.post("/", data={"email": "a@example.com", "password": "right"})
    assert 'name="code"' in page.text and not tokens.exists()
    page = client.post("/", data={"code": "000000"})
    assert "rejected" in page.text and 'name="code"' in page.text
    page = client.post("/", data={"code": " 123456 "})
    assert "Connected" in page.text
    assert tokens.read_text() == "new" and server.calls == ["stop", "start"]


def test_login_without_code(setup, monkeypatch):
    monkeypatch.setattr(FakeGarmin, "mfa", False)
    client, _, tokens = setup
    client.post("/", data={"email": "a@example.com", "password": "right"})
    assert tokens.exists()


def test_failed_login_keeps_old_tokens(setup, monkeypatch, capfd):
    monkeypatch.setattr(FakeGarmin, "mfa", False)
    client, server, tokens = setup
    os.makedirs(tokens.parent)
    tokens.write_text("old")
    page = client.post("/", data={"email": "a@example.com", "password": "wrong"})
    assert "rejected" in page.text
    monkeypatch.setattr(FakeGarmin, "tokens_work", False)
    client.post("/", data={"email": "a@example.com", "password": "right"})
    assert tokens.read_text() == "old" and server.calls == []
    assert "secret" not in page.text + "".join(capfd.readouterr())


def test_expired_code(setup, monkeypatch):
    client, _, tokens = setup
    client.post("/", data={"email": "a@example.com", "password": "right"})
    monkeypatch.setattr(run, "MFA_TIMEOUT", 0)
    page = client.post("/", data={"code": "123456"})
    assert 'name="password"' in page.text and not tokens.exists()


def test_only_home_assistant_can_open_page(setup):
    client = TestClient(run.build_app(FakeServer()), client=("172.30.33.5", 1))
    assert client.get("/").status_code == 403
