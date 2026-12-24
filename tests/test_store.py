import os
import uuid

import pytest

from benchmarks.generate import make
from fairvision.agent.runner import run

URL = os.environ.get("TEST_DATABASE_URL")


@pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL is not set")
def test_a_run_is_stored_in_postgresql():
    from fairvision.server.store import PostgresRecorder

    recorder = PostgresRecorder(URL)
    case = make("direct", 1)
    result = run(case.data(), ["income", "history"], ["sim"], model=case.model, recorder=recorder)
    stored = recorder.read(result.run_id)
    assert stored["status"] == "finished"
    assert stored["verdict"] == result.finding.verdict.value
    assert [c["tool"] for c in stored["calls"]] == [s.tool for s in result.steps]


@pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL is not set")
def test_checks_are_saved_replaced_listed_and_deleted():
    from fairvision.server.store import PostgresRecorder

    recorder = PostgresRecorder(URL)
    check_id = str(uuid.uuid4())
    recorder.save(check_id, {"status": "running"})
    recorder.save(check_id, {"status": "finished"})
    assert recorder.load(check_id) == {"status": "finished"}
    assert check_id in [i for i, _ in recorder.all()]
    recorder.delete(check_id)
    assert recorder.load(check_id) is None
    assert recorder.load("not-a-uuid") is None
