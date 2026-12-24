"""The Gemini client against a stand-in for Google's server, and the daily cap on hosted checks."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from fastapi.testclient import TestClient
from google.genai.types import HttpRetryOptions

from fairvision.agent import runner
from fairvision.server.app import create_app
from test_api import finish

SPEC = "google:gemini-3.5-flash-lite"
WHY = {"hypothesis": "Gender is used.", "reason": "Change it and see."}
PLAN = [("describe_data", WHY), ("compare_rates", WHY), ("flip_field", WHY), ("match_people", WHY),
        ("finish", {"explanation": "The groups are not treated the same."})]


class Google:
    """Answers generateContent with one planned tool call at a time, after the given errors."""

    def __init__(self):
        self.requests, self.errors, self.turn = [], [], 0
        google = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                google.requests.append((self.path, self.headers["x-goog-api-key"], body))
                if google.errors:
                    status = google.errors.pop(0)
                    answer = {"error": {"code": status, "message": "Refused.", "status": "ERROR"}}
                else:
                    status = 200
                    name, args = PLAN[google.turn % len(PLAN)]
                    google.turn += 1
                    answer = {"candidates": [{"finishReason": "STOP", "content": {"role": "model", "parts": [
                        {"functionCall": {"name": name, "args": args}, "thoughtSignature": "c2lnbmVk"}]}}]}
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(answer).encode())

            def log_message(self, *_):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


@pytest.fixture
def google(monkeypatch):
    fake = Google()
    monkeypatch.setenv("GOOGLE_GEMINI_BASE_URL", fake.url)
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("FAIRVISION_MODEL", SPEC)
    monkeypatch.setattr(runner, "GOOGLE_RETRIES", HttpRetryOptions(attempts=3, initial_delay=0.01, max_delay=0.02))
    yield fake
    fake.server.shutdown()
    fake.server.server_close()


@pytest.fixture
def client(tmp_path, google):
    with TestClient(create_app(data_dir=tmp_path, allowed_hosts=["localhost"]), base_url="http://localhost") as c:
        yield c


def check_sample(client, consent=True):
    info = client.post("/api/sample").json()
    return finish(client, {"file_id": info["file_id"], "setup": info["suggested"], "model": {"kind": "sample"},
                           "consent": consent})


def test_gemini_chooses_the_tests(client, google):
    result = check_sample(client)
    assert result["status"] == "finished" and not result["agent_unavailable"]
    assert [s["tool"] for s in result["steps"]] == [name for name, _ in PLAN[:-1]]
    assert len(google.requests) == len(PLAN)
    path, key, _ = google.requests[0]
    assert path.endswith("/models/gemini-3.5-flash-lite:generateContent") and key == "test-key"
    # Gemini rejects a conversation whose thought signatures were dropped.
    assert "c2lnbmVk" in json.dumps(google.requests[-1][2])


def test_a_minute_limit_is_waited_out(client, google):
    google.errors = [429, 503]
    result = check_sample(client)
    assert not result["agent_unavailable"] and len(google.requests) == len(PLAN) + 2


@pytest.mark.parametrize("errors,requests", [([429] * 3, 3), ([400], 1)], ids=["quota used up", "wrong key"])
def test_a_refusal_falls_back_to_the_fixed_tests(client, google, errors, requests):
    google.errors = errors
    result = check_sample(client)
    assert result["status"] == "finished" and result["agent_unavailable"] and result["verdict"]
    assert len(google.requests) == requests


def test_nothing_is_sent_without_consent(client, google):
    file_id = client.post("/api/sample").json()["file_id"]
    preview = client.get(f"/api/files/{file_id}/preview").json()
    assert preview["hosted"] and preview["model"] == SPEC and "Google may use what is sent" in preview["preview"]
    assert check_sample(client, consent=False)["status"] == "finished"
    assert google.requests == []


def test_a_missing_key_does_not_stop_checks(client, google, monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "")
    file_id = client.post("/api/sample").json()["file_id"]
    assert client.get(f"/api/files/{file_id}/preview").json()["model"] is None
    result = check_sample(client)
    assert result["status"] == "finished" and result["agent_unavailable"]


def test_after_the_daily_cap_the_fixed_tests_run(tmp_path, google, monkeypatch):
    monkeypatch.setenv("FAIRVISION_DAILY_AI_CHECKS", "1")
    monkeypatch.setattr(runner, "quota_day", lambda: "2026-12-24")
    with TestClient(create_app(data_dir=tmp_path, allowed_hosts=["localhost"]), base_url="http://localhost") as c:
        check_sample(c, consent=False)  # does not use the allowance
        assert not check_sample(c)["agent_unavailable"]
        sent = len(google.requests)
        capped = check_sample(c)
        assert capped["status"] == "finished" and capped["agent_unavailable"] and capped["verdict"]
        assert len(google.requests) == sent
        monkeypatch.setattr(runner, "quota_day", lambda: "2026-12-25")
        assert not check_sample(c)["agent_unavailable"]
