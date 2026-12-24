from fastapi.testclient import TestClient

from fairvision import __version__
from fairvision.server.app import create_app


def client(database_url=None, host="localhost"):
    app = create_app(database_url=database_url, allowed_hosts=["localhost"])
    return TestClient(app, base_url=f"http://{host}")


def test_health_says_so_when_no_database_is_configured():
    body = client().get("/api/health").json()
    assert body == {"version": __version__, "database": "not configured"}


def test_health_fails_when_the_database_cannot_be_reached():
    # Port 1 on the local machine has no database listening.
    res = client("postgresql://u:secret@127.0.0.1:1/db").get("/api/health")
    assert res.status_code == 503
    assert res.json() == {"version": __version__, "database": "unreachable"}
    assert "secret" not in res.text


def test_unexpected_host_header_is_rejected():
    assert client(host="attacker.example").get("/api/health").status_code == 400
