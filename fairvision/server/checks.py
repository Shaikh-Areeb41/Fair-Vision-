"""Running checks, and answering questions about finished ones."""
from __future__ import annotations

import json
import logging
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from fairvision import sample
from fairvision.adapters.http import ModelError, http_model
from fairvision.agent import runner
from fairvision.engine.alternatives import alternatives, repayment_range
from fairvision.engine.load import load_csv, propose
from fairvision.engine.match import binned
from fairvision.engine.rates import score
from fairvision.engine.schema import Column, Data, SchemaError, Setup, Threshold, _clean, prepare
from fairvision.engine.stats import wilson
from fairvision.server import schemas

SUGGESTED = schemas.SetupIn(
    outcome="decision", positive="Approved", group=schemas.GroupIn(column="gender", a="female", b="male"),
    legitimate=["income", "repayment_history"], other=["sim_in_own_name"], repaid="repaid")


# Hosted checks a day. Each makes at most 16 requests, so this stays under a free quota of 500.
HOSTED_LIMIT = 25
log = logging.getLogger(__name__)


class Problem(Exception):
    def __init__(self, code: str, message: str, status: int = 422) -> None:
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def number(x) -> float | None:
    return None if x is None or x != x else float(x)


class Run:
    def __init__(self) -> None:
        self.events: list[dict] = []
        self.changed = threading.Condition()
        self.stop = threading.Event()

    def add(self, event: dict) -> None:
        with self.changed:
            self.events.append(event)
            self.changed.notify_all()


class Checks:
    def __init__(self, data_dir: Path, store, language_model: str | None,
                 hosted_limit: int = HOSTED_LIMIT) -> None:
        self.dir, self.store, self.language_model = Path(data_dir), store, language_model
        self.hosted_limit = hosted_limit
        self.dir.mkdir(parents=True, exist_ok=True)
        self.runs: dict[str, Run] = {}
        self.cache: dict[str, tuple] = {}

    # Files

    def _path(self, file_id: str, suffix: str = "csv") -> Path:
        try:
            return self.dir / f"{uuid.UUID(file_id).hex}.{suffix}"
        except ValueError:
            raise Problem("not_found", "That file does not exist.", 404) from None

    def add_file(self, name: str, content: bytes, is_sample: bool = False) -> schemas.FileOut:
        if Path(name).suffix.lower() != ".csv":
            raise Problem("wrong_type", "Only CSV files can be read.")
        file_id = uuid.uuid4().hex
        path = self._path(file_id)
        path.write_bytes(content)
        try:
            loaded = load_csv(path)
            proposal = propose(loaded.frame)
            columns = []
            for column in loaded.frame.columns:
                values = _clean(loaded.frame[column])
                present = values[values != ""]
                numeric = bool(len(present)) and pd.to_numeric(present, errors="coerce").notna().all()
                columns.append(schemas.Column(name=column, numeric=bool(numeric),
                                              values=[str(v) for v in present.value_counts().index[:20]]))
            groupable = [c for c in columns if 2 <= len(c.values) <= 19 or c.numeric and len(c.values) > 2]
            if not proposal.outcome_candidates or len(groupable) < 2:
                raise Problem("no_group", "No column here can be used as a yes/no decision with groups to compare.")
        except Problem:
            path.unlink()
            raise
        except ValueError as error:
            path.unlink()
            raise Problem("unreadable", str(error)) from None
        info = schemas.FileOut(
            file_id=file_id, name=Path(name).name[:120], rows=len(loaded.frame), dropped_rows=loaded.dropped_rows,
            sample=is_sample, columns=columns, outcome_candidates=proposal.outcome_candidates,
            protected_candidates=proposal.protected_candidates, suggested=SUGGESTED if is_sample else None)
        self._path(file_id, "json").write_text(info.model_dump_json(), encoding="utf-8")
        return info

    def add_sample(self) -> schemas.FileOut:
        return self.add_file("sample-loans.csv", sample.frame().to_csv(index=False).encode("utf-8"), True)

    def file(self, file_id: str) -> schemas.FileOut:
        path = self._path(file_id, "json")
        if not path.exists():
            raise Problem("not_found", "That file does not exist.", 404)
        return schemas.FileOut.model_validate_json(path.read_text(encoding="utf-8"))

    # Setup

    def _data(self, file_id: str, setup: schemas.SetupIn) -> Data:
        frame = load_csv(self._path(file_id)).frame
        g = setup.group
        group = Threshold(g.column, g.cutoff) if g.cutoff is not None else Column(g.column, g.a, g.b, g.merge)
        for name in [*setup.legitimate, *setup.other, *([setup.repaid] if setup.repaid else [])]:
            if name not in frame.columns:
                raise Problem("group_value", f"There is no column '{name}'.")
        try:
            return prepare(frame, Setup(setup.outcome, setup.positive, group, setup.negative))
        except SchemaError as error:
            raise Problem("group_value", str(error)) from None

    def _model(self, data: Data, spec: schemas.ModelIn, setup: schemas.SetupIn, is_sample: bool):
        if spec.kind == "none":
            return None
        if spec.kind == "sample":
            if not is_sample:
                raise Problem("model_failed", "The sample model only scores the sample.")
            return sample.model(data.frame)
        try:
            predict = http_model(spec.url or "", [setup.outcome, *([setup.repaid] if setup.repaid else [])])
            score(predict, data.frame.head(2))
        except ValueError as error:
            raise Problem("model_failed", str(error)) from None
        return predict

    def _language_model(self) -> runner.LanguageModel | None:
        if not self.language_model:
            return None
        try:
            return runner.language_model(self.language_model)
        except Exception as error:  # a missing key or a misspelt name must not stop checks from running
            log.warning("%s cannot be used: %s", self.language_model, error)
            return None

    def preview(self, file_id: str) -> schemas.PreviewOut:
        llm = self._language_model()
        if llm is None:
            return schemas.PreviewOut(model=None, hosted=False, preview=None)
        info = self.file(file_id)
        text = ("Your column names, their types, the two group names and group totals, then the results of "
                "each test. Groups under 10 people are withheld. No rows are sent.\n\n"
                f"Columns: {json.dumps([c.name for c in info.columns], ensure_ascii=False)}\n\n{runner.INSTRUCTIONS}")
        if llm.name.startswith("google:"):
            text = ("On a free Google AI Studio key, Google may use what is sent to improve its products. "
                    "Do not agree for real or confidential data.\n\n" + text)
        return schemas.PreviewOut(model=llm.name, hosted=llm.hosted, preview=text)

    # Running

    def start(self, body: schemas.CheckIn) -> str:
        info = self.file(body.file_id)
        data = self._data(body.file_id, body.setup)
        model = self._model(data, body.model, body.setup, info.sample)
        llm = self._language_model()
        unavailable = llm is None and bool(self.language_model)
        if llm and llm.hosted and not body.consent:
            llm = None  # no consent, so nothing leaves the machine
        if llm and llm.hosted and not self.store.reserve_hosted(self.hosted_limit):
            log.warning("The daily limit of %s checks with a hosted model is reached.", self.hosted_limit)
            llm, unavailable = None, True
        check_id = str(uuid.uuid4())
        labels = list(data.setup.group.labels())
        doc = schemas.CheckOut(
            id=check_id, status="running", file_name=info.name, sample=info.sample, rows=info.rows,
            setup=body.setup, labels=labels, has_model=model is not None,
            mode="decisions and model" if model else "decisions only")
        private = {"file_id": body.file_id, "model": body.model.model_dump(),
                   "created": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        self.store.save(check_id, {"public": doc.model_dump(), "private": private})
        run = self.runs[check_id] = Run()
        self.cache[check_id] = (data, model)
        threading.Thread(target=self._work, args=(check_id, run, data, model, llm, unavailable, body, doc, private),
                         daemon=True).start()
        return check_id

    def _work(self, check_id, run: Run, data, model, llm, unavailable, body, doc: schemas.CheckOut, private) -> None:
        setup = body.setup
        try:
            def step(s: runner.Step) -> None:
                item = schemas.Step(tool=s.tool, hypothesis=s.hypothesis, reason=s.reason, facts=s.facts,
                                    added_by_fairvision=s.added_by_fairvision)
                doc.steps.append(item)
                run.add({"type": "step", "step": item.model_dump()})

            result = runner.run(data, setup.legitimate, setup.other, model=model, language_model=llm,
                                consent=body.consent, recorder=self.store, stop=run.stop, margin=setup.margin,
                                on_step=step)
            doc.status = result.status
            if result.finding:
                doc.verdict = result.finding.verdict.value
                doc.test_verdicts = {k: v.value for k, v in result.finding.tests.items()}
                doc.explanation, doc.explanation_source = result.explanation, result.explanation_source
                doc.agent_unavailable = unavailable or result.agent_unavailable
                doc.tests = self._tests(data, model, setup)
                doc.repayment = bool(setup.repaid)
                doc.candidates = self._candidates(check_id, data, setup)
        except (ModelError, ValueError) as error:
            doc.status, doc.error = "failed", str(error)
        except Exception as error:  # the interface must always hear how it ended
            doc.status, doc.error = "failed", type(error).__name__
        finally:
            if self.store.load(check_id) is not None:  # not deleted meanwhile
                self.store.save(check_id, {"public": doc.model_dump(), "private": private})
            run.add({"type": "end", "status": doc.status})

    def _tests(self, data: Data, model, setup) -> dict:
        from fairvision.engine.check import check

        out = {}
        for name, t in check(data, [f for f in setup.legitimate], model=model, margin=setup.margin).tests.items():
            low, high = t.interval
            entry = {"low": number(low), "high": number(high), "smallest_group": t.smallest_group}
            if name == "rates":
                entry |= {"approved_a": t.k_a, "total_a": t.n_a, "approved_b": t.k_b, "total_b": t.n_b,
                          "gap": number(t.gap), "missing": t.missing_a + t.missing_b + sum(t.stray)}
            elif name == "match":
                entry |= {"gap": number(t.gap), "matched": t.matched_a + t.matched_b,
                          "unmatched": t.unmatched_a + t.unmatched_b, "features": list(t.features)}
            else:
                entry |= {"changed": t.changed, "scored": t.scored, "share": number(t.share)}
            out[name] = entry
        return out

    def _candidates(self, check_id: str, data: Data, setup) -> list[schemas.CandidateOut]:
        features = [f for f in [*setup.legitimate, *setup.other] if f != setup.repaid]
        result = alternatives(data, features)
        self.cache[check_id + ":alternatives"] = result
        out = []
        for c in result.candidates:
            entry = schemas.CandidateOut(
                name=c.name, features=c.features, agreement=c.agreement_with_past_decisions, gap=c.gap,
                low=c.interval[0], high=c.interval[1], rows_scored=c.rows_scored)
            if setup.repaid:
                rows = data.frame.loc[result.test_rows]
                words = _clean(rows[setup.repaid]).str.casefold()
                repaid = np.where(words == "", np.nan, (words == setup.repaid_yes.casefold()).astype(float))
                span = repayment_range(c.predict(rows) == 1, data.outcome[result.test_rows] == 1, repaid)
                entry.unpaid_low, entry.unpaid_high = span.low, span.high
            out.append(entry)
        return out

    # Finished checks

    def stored(self, check_id: str) -> dict:
        doc = self.store.load(check_id)
        if doc is None:
            raise Problem("not_found", "That check does not exist.", 404)
        return doc

    def get(self, check_id: str) -> schemas.CheckOut:
        out = schemas.CheckOut.model_validate(self.stored(check_id)["public"])
        if out.status == "running" and check_id not in self.runs:
            out.status, out.error = "failed", "The server restarted while this check was running."
        return out

    def _loaded(self, check_id: str):
        doc = self.stored(check_id)
        public = schemas.CheckOut.model_validate(doc["public"])
        if check_id not in self.cache:
            data = self._data(doc["private"]["file_id"], public.setup)
            spec = schemas.ModelIn.model_validate(doc["private"]["model"])
            self.cache[check_id] = (data, self._model(data, spec, public.setup, public.sample))
        return public, *self.cache[check_id]

    def _answers(self, check_id: str, name: str, gender: bool, sim: bool, flipped: bool, loans: int):
        """Answers for the chosen view: (public, data, scorer or None, rows, ok, changed)."""
        public, data, model = self._loaded(check_id)
        rows = data.frame.index.to_numpy()
        changed = np.zeros(len(rows), bool)
        if name == "past":
            return public, data, None, rows, data.outcome.to_numpy(), changed
        if name.startswith("candidate:"):
            result = self.cache.get(check_id + ":alternatives")
            if result is None:
                features = [f for f in [*public.setup.legitimate, *public.setup.other] if f != public.setup.repaid]
                result = self.cache[check_id + ":alternatives"] = alternatives(data, features)
            index = name.partition(":")[2]
            if not index.isdigit() or int(index) >= len(result.candidates):
                raise Problem("not_found", "There is no such model.", 404)
            candidate = result.candidates[int(index)]
            rows = np.array(result.test_rows)
            return (public, data, candidate.predict, rows, candidate.predict(data.frame.loc[rows]),
                    np.zeros(len(rows), bool))
        if name == "sample" and public.sample and public.has_model:
            if not 1 <= loans < len(rows):
                raise Problem("group_value", "Choose a number of loans smaller than the number of applicants.")
            scorer = sample.model(data.frame, gender, sim, loans)
        elif name == "flip" and model is not None:
            scorer, flipped = model, True
        elif name == "model" and model is not None:
            scorer = model
        else:
            raise Problem("no_model", "This view needs a model, and only past decisions were given.")
        before = score(scorer, data.frame).to_numpy()
        if flipped:
            group = data.setup.group
            values = None
            swapped = group.set_to(data.frame, data.group == "a", "b", values)
            swapped = group.set_to(swapped, data.group == "b", "a", values)
            ok = score(scorer, swapped).to_numpy()
            changed = (ok != before) & ~np.isnan(ok) & ~np.isnan(before)
        else:
            ok = before
            if name == "sample":
                today = score(sample.model(data.frame, True, True, loans), data.frame).to_numpy()
                changed = ok != today
        return public, data, scorer, rows, ok, changed

    def view(self, check_id: str, name: str, gender: bool, sim: bool, flipped: bool, loans: int) -> schemas.ViewOut:
        public, data, _, rows, ok, changed = self._answers(check_id, name, gender, sim, flipped, loans)
        side = data.group.loc[rows]
        out = schemas.ViewOut(
            rows=rows.tolist(), side=[s if isinstance(s, str) else None for s in side],
            ok=[None if v != v else bool(v) for v in ok], changed=changed.tolist(),
            held_out=name.startswith("candidate:"))
        out.strength = self._strength(public, data, rows, ok, side)
        return out

    def _strength(self, public, data, rows, ok, side) -> schemas.Strength | None:
        frame = data.frame.loc[rows]
        for name in reversed(public.setup.legitimate):
            values = _clean(frame[name])
            numbers = pd.to_numeric(values, errors="coerce")
            if numbers.notna().sum() > 10 and numbers.nunique() > 2:
                bands = binned(frame[name])
                order = numbers.groupby(bands).median().dropna().sort_values().index
                out = []
                for band in order:
                    cells = {}
                    for s in "ab":
                        answers = ok[((bands == band) & (side == s)).to_numpy()]
                        answers = answers[~np.isnan(answers)]
                        if len(answers):
                            k, n = float(answers.sum()), len(answers)
                            cells[s] = [k / n, *wilson(k, n)]
                        else:
                            cells[s] = None
                    out.append(schemas.Band(**cells))
                return schemas.Strength(column=name, bands=out)
        return None

    def person(self, check_id: str, row: int, name: str, gender: bool, sim: bool, loans: int) -> schemas.PersonOut:
        public, data, scorer, *_ = self._answers(check_id, name, gender, sim, False, loans)
        if not 0 <= row < len(data.frame):
            raise Problem("not_found", "There is no such applicant.", 404)
        one = data.frame.iloc[[row]]
        side = data.group.iloc[row] if isinstance(data.group.iloc[row], str) else None
        setup = public.setup
        columns = [setup.group.column, *setup.legitimate, *setup.other]
        recorded = data.outcome.iloc[row]
        answer = flipped = None
        if scorer is not None:
            answer = score(scorer, one).iloc[0]
            if side and public.has_model and not name.startswith("candidate:"):
                swapped = data.setup.group.set_to(one, pd.Series(True, index=one.index), "b" if side == "a" else "a", None)
                flipped = score(scorer, swapped).iloc[0]
        as_bool = lambda v: None if v is None or v != v else bool(v)
        return schemas.PersonOut(
            row=row, side=side, values={c: str(one[c].iloc[0]) for c in columns if c in one.columns},
            recorded=as_bool(recorded), answer=as_bool(answer), flipped=as_bool(flipped))

    def decide(self, check_id: str, body: schemas.DecisionIn) -> schemas.Decision:
        if not body.name.strip() or not body.reason.strip():
            raise Problem("group_value", "A name and a reason are both needed.")
        doc = self.stored(check_id)
        decision = schemas.Decision(view=body.view, name=body.name.strip(), reason=body.reason.strip(),
                                    date=datetime.now(timezone.utc).date().isoformat())
        doc["public"]["decision"] = decision.model_dump()
        self.store.save(check_id, doc)
        return decision

    def recent(self) -> list[schemas.Recent]:
        return [schemas.Recent(id=i, file_name=d["public"]["file_name"], created=d["private"]["created"],
                               verdict=d["public"]["verdict"]) for i, d in self.store.all()]

    def delete(self, check_id: str) -> None:
        file_id = self.stored(check_id)["private"]["file_id"]
        if run := self.runs.pop(check_id, None):
            run.stop.set()
        self.cache.pop(check_id, None)
        self.cache.pop(check_id + ":alternatives", None)
        self.store.delete(check_id)
        if not any(d["private"]["file_id"] == file_id for _, d in self.store.all()):
            for suffix in ("csv", "json"):
                self._path(file_id, suffix).unlink(missing_ok=True)
