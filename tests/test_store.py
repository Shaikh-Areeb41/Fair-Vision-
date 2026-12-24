import os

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
