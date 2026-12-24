"""A scoring address on this machine. POST {"rows": [...]} -> {"answers": [1, 0, null]}."""
from __future__ import annotations

import json
import urllib.request
from urllib.parse import urlparse

import numpy as np
import pandas as pd

LOCAL = {"localhost", "127.0.0.1", "::1", "host.docker.internal"}
BATCH = 5000


class ModelError(ValueError):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def http_model(url: str, exclude: list[str]):
    """`exclude` columns, such as the past decision, are never sent to the model."""
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or parts.hostname not in LOCAL:
        raise ModelError("The model address must be on this machine, for example http://localhost:9000/score.")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)

    def predict(frame: pd.DataFrame) -> np.ndarray:
        rows = frame.drop(columns=[c for c in exclude if c in frame.columns]).to_dict("records")
        answers: list = []
        for start in range(0, len(rows), BATCH):
            body = json.dumps({"rows": rows[start:start + BATCH]}).encode("utf-8")
            request = urllib.request.Request(url, body, {"Content-Type": "application/json"})
            try:
                with opener.open(request, timeout=30) as response:
                    answers += json.load(response)["answers"]
            except (OSError, ValueError, KeyError, TypeError) as error:
                raise ModelError(f"The model did not answer: {type(error).__name__}.") from None
        if len(answers) != len(rows) or any(a not in (0, 1, None) for a in answers):
            raise ModelError("The model must return one answer of 1, 0 or null for every row.")
        return np.array([np.nan if a is None else a for a in answers], float)

    return predict
