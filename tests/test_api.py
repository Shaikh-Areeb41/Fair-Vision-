import json
import time

import pytest
from fastapi.testclient import TestClient

from fairvision.server.app import create_app

CSV = "gender,decision\n" + "".join(
    f"{g},{'Approved' if i < k else 'Rejected'}\n" for g, k in (("female", 300), ("male", 600)) for i in range(1000))


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(data_dir=tmp_path, allowed_hosts=["localhost"]), base_url="http://localhost") as c:
        c.data_dir = tmp_path
        yield c


def upload(client, text=CSV, name="loans.csv"):
    return client.post("/api/files", files={"file": (name, text.encode("utf-8"), "text/csv")})


def finish(client, body):
    created = client.post("/api/checks", json=body)
    assert created.status_code == 201, created.text
    check_id = created.json()["id"]
    for _ in range(600):
        result = client.get(f"/api/checks/{check_id}").json()
        if result["status"] != "running":
            return result
        time.sleep(0.1)
    raise AssertionError("the check did not finish")


def decisions_only(file_id):
    return {"file_id": file_id, "setup": {"outcome": "decision", "positive": "Approved",
            "group": {"column": "gender", "a": "female", "b": "male"}}, "model": {"kind": "none"}}


def sample(client):
    info = client.post("/api/sample").json()
    return finish(client, {"file_id": info["file_id"], "setup": info["suggested"], "model": {"kind": "sample"}})


@pytest.mark.parametrize("name,text,code", [
    ("loans.xlsx", "x", "wrong_type"),
    ("model.pkl", "x", "wrong_type"),
    ("loans.csv", "", "unreadable"),
    ("loans.csv", "a,b\n1,2\n2,3\n3,4\n", "no_group"),
])
def test_files_that_cannot_be_used(client, name, text, code):
    response = upload(client, text, name)
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == code


def test_upload_proposes_and_does_not_decide(client):
    info = upload(client).json()
    assert info["rows"] == 2000 and "decision" in info["outcome_candidates"]
    assert "gender" in info["protected_candidates"]


def test_a_wrong_group_value_is_explained(client):
    body = decisions_only(upload(client).json()["file_id"])
    body["setup"]["group"]["a"] = "Female"
    response = client.post("/api/checks", json=body)
    assert response.status_code == 422 and "female" in response.json()["detail"]["message"]


def test_a_decisions_only_check(client):
    result = finish(client, decisions_only(upload(client).json()["file_id"]))
    assert result["status"] == "finished" and result["verdict"] == "unfair treatment found"
    assert not result["has_model"] and "flip" not in result["tests"]
    assert result["tests"]["rates"]["approved_a"] == 300
    view = client.get(f"/api/checks/{result['id']}/view", params={"name": "past"}).json()
    assert sum(view["ok"]) == 900 and not any(view["changed"])
    assert client.get(f"/api/checks/{result['id']}/view", params={"name": "flip"}).status_code == 422


def test_steps_are_streamed(client):
    result = finish(client, decisions_only(upload(client).json()["file_id"]))
    with client.stream("GET", f"/api/checks/{result['id']}/events") as stream:
        events = [json.loads(line[6:]) for line in stream.iter_lines() if line.startswith("data: ")]
    assert [e["type"] for e in events][-1] == "end"
    assert [e["step"]["tool"] for e in events[:-1]] == [s["tool"] for s in result["steps"]]


def test_the_sample_has_a_model_whose_switches_work(client):
    result = sample(client)
    url = f"/api/checks/{result['id']}/view"
    flipped = client.get(url, params={"name": "sample", "gender": True, "sim": True, "flip": True, "loans": 300}).json()
    assert sum(flipped["changed"]) > 0
    fewer = client.get(url, params={"name": "sample", "gender": False, "sim": False, "loans": 200}).json()
    assert sum(fewer["ok"]) == 200
    assert result["repayment"] is True
    assert all(c["unpaid_low"] <= c["unpaid_high"] for c in result["candidates"])


def test_one_applicant_with_two_answers(client):
    result = sample(client)
    person = client.get(f"/api/checks/{result['id']}/people/0", params={"name": "sample"}).json()
    assert person["answer"] in (True, False) and person["flipped"] in (True, False)
    assert "gender" in person["values"]


def test_decision_and_record(client):
    result = sample(client)
    url = f"/api/checks/{result['id']}"
    assert client.post(url + "/decision", json={"view": "past", "name": " ", "reason": ""}).status_code == 422
    saved = client.post(url + "/decision",
                        json={"view": "past", "name": "<b>A</b>", "reason": "=HYPERLINK(1)"}).json()
    assert saved["name"] == "<b>A</b>"
    html = client.get(url + "/record", params={"format": "html"}).text
    assert "<b>A</b>" not in html and "&lt;b&gt;A" in html
    record = client.get(url + "/record", params={"format": "json"}).json()
    assert record["decision"]["reason"] == "=HYPERLINK(1)" and record["verdict"]


def test_delete_removes_the_check_and_its_file(client):
    info = upload(client).json()
    result = finish(client, decisions_only(info["file_id"]))
    assert client.get("/api/checks").json()[0]["id"] == result["id"]
    assert client.delete(f"/api/checks/{result['id']}").status_code == 204
    assert client.get(f"/api/checks/{result['id']}").status_code == 404
    assert client.get("/api/checks").json() == []
    assert not list(client.data_dir.glob("*.csv"))


def test_requests_from_another_site_are_refused(client):
    response = client.post("/api/sample", headers={"Origin": "https://attacker.example"})
    assert response.status_code == 403


def test_a_model_address_must_be_on_this_machine(client):
    body = decisions_only(upload(client).json()["file_id"])
    body["model"] = {"kind": "url", "url": "http://169.254.169.254/latest"}
    assert client.post("/api/checks", json=body).json()["detail"]["code"] == "model_failed"
    body["model"] = {"kind": "url", "url": "http://127.0.0.1:1/score"}
    assert client.post("/api/checks", json=body).json()["detail"]["code"] == "model_failed"


def test_large_uploads_are_refused(tmp_path):
    app = create_app(data_dir=tmp_path, allowed_hosts=["localhost"], max_upload=100)
    with TestClient(app, base_url="http://localhost") as c:
        assert upload(c).status_code == 413
