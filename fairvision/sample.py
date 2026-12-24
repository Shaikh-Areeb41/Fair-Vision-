"""600 synthetic loan applicants with planted bias, and the model that decided them."""
from __future__ import annotations

import numpy as np
import pandas as pd

LOANS = 300
ON_GENDER, ON_SIM = 0.62, 0.55


def _merit(frame: pd.DataFrame) -> np.ndarray:
    income = (frame.income.astype(float) - 62_000) / 15_000
    history = (frame.repayment_history.astype(float) - 6.5) / 1.8
    return (0.6 * income + 0.8 * history).to_numpy()


def scores(frame: pd.DataFrame, gender: bool = True, sim: bool = True) -> np.ndarray:
    return (_merit(frame) - ON_GENDER * gender * (frame.gender == "female").to_numpy()
            - ON_SIM * sim * (frame.sim_in_own_name == "no").to_numpy())


def cutoff(frame: pd.DataFrame, gender: bool = True, sim: bool = True, loans: int = LOANS) -> float:
    """One cutoff for everybody, set so that `loans` people are approved."""
    return float(np.sort(scores(frame, gender, sim))[::-1][loans])


def model(frame: pd.DataFrame, gender: bool = True, sim: bool = True, loans: int = LOANS):
    """A scorer with the cutoff fixed on `frame`, so changing someone's fields cannot move it."""
    cut = cutoff(frame, gender, sim, loans)
    return lambda rows: (scores(rows, gender, sim) > cut).astype(float)


def frame() -> pd.DataFrame:
    random = np.random.default_rng(20270114)
    n = 600
    woman = np.arange(n) % 2 == 0
    income = np.round(62_000 + random.standard_normal(n) * 15_000, -2)
    history = np.clip(np.round(6.5 + random.standard_normal(n) * 1.8, 1), 0, 10)
    sim = random.random(n) < np.where(woman, 0.42, 0.94)
    out = pd.DataFrame({
        "gender": np.where(woman, "female", "male"),
        "income": income.astype(int).astype(str),
        "repayment_history": history.astype(str),
        "sim_in_own_name": np.where(sim, "yes", "no"),
    })
    approved = model(out)(out) == 1
    repaid = random.random(n) < 1 / (1 + np.exp(-(1.5 + 1.5 * _merit(out))))
    out["decision"] = np.where(approved, "Approved", "Declined")
    # Repayment is only ever known for people who were given a loan.
    out["repaid"] = np.where(approved, np.where(repaid, "yes", "no"), "")
    return out
