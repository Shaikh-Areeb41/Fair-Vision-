"""Run an investigation, with or without a language model."""
from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

from google.genai.types import HttpRetryOptions
from pydantic_ai import Agent, ModelRetry, Tool, ToolOutput, UsageLimits
from pydantic_ai.exceptions import UsageLimitExceeded
from pydantic_ai.models import Model as ChatModel
from pydantic_ai.models import infer_model
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.google import GoogleProvider
from pydantic_ai.providers.ollama import OllamaProvider

from fairvision import __version__
from fairvision.agent.number_check import Allowed, unsupported
from fairvision.agent.tools import ToolError, Toolbox, render
from fairvision.engine.check import check
from fairvision.engine.rates import Model
from fairvision.engine.schema import Data
from fairvision.engine.verdict import MARGIN, MIN_GROUP, Finding, Verdict

MAX_CALLS = 12
AGENT_CALLS = MAX_CALLS - 2  # two are kept for tests FairVision adds itself
INSTRUCTIONS = (Path(__file__).parent / "prompts" / "instructions.txt").read_text(encoding="utf-8")
FIRST_MESSAGE = "Investigate the data. Use describe_data to see it."
CHALLENGES = ("flip_field", "match_people", "neutralise_feature")
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "host.docker.internal"}
# Free Google keys allow few requests a minute and one check can use them up, so wait out the minute: 4+8+16+32 s.
GOOGLE_RETRIES = HttpRetryOptions(attempts=5, initial_delay=4, max_delay=32)
GOOGLE_TIMEOUT = 60  # seconds for one request
log = logging.getLogger(__name__)
WITHHELD = "Not shown: it quoted a number that no test returned."


class ConsentRequired(Exception):
    pass


class _Stopped(Exception):
    pass


@dataclass(frozen=True)
class LanguageModel:
    model: ChatModel
    hosted: bool  # True if anything sent to it leaves this machine
    name: str


def language_model(spec: str) -> LanguageModel:
    """'ollama:<name>' or '<provider>:<name>'."""
    provider, _, name = spec.partition(":")
    if provider == "google":
        google = GoogleProvider(retry_options=GOOGLE_RETRIES)
        return LanguageModel(GoogleModel(name, provider=google, settings={"timeout": GOOGLE_TIMEOUT}), True, spec)
    if provider != "ollama":
        return LanguageModel(infer_model(spec), True, spec)
    url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    # Ollama's "cloud" models run elsewhere even though the request goes to this machine.
    hosted = urlparse(url).hostname not in LOCAL_HOSTS or name.endswith(("-cloud", ":cloud"))
    return LanguageModel(OpenAIChatModel(name, provider=OllamaProvider(base_url=url)), hosted, spec)


@dataclass(frozen=True)
class Step:
    tool: str
    hypothesis: str
    reason: str
    summary: str
    sent: dict
    added_by_fairvision: bool = False
    facts: dict = field(default_factory=dict)  # for this machine only


@dataclass
class Result:
    run_id: str
    status: str  # "finished" or "stopped"
    finding: Finding | None
    steps: list[Step]
    explanation: str
    explanation_source: str  # "language model" or "template"
    agent_unavailable: bool
    allowed: Allowed
    names: list[str]


def quota_day() -> str:
    """Google's daily limits reset at midnight Pacific time, so the cap on hosted checks does too."""
    return datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()


class MemoryRecorder:
    def __init__(self) -> None:
        self.hosted: dict[str, int] = {}  # checks per day
        self.lock = threading.Lock()
        self.runs: list[dict] = []
        self.checks: dict[str, str] = {}  # newest last

    def reserve_hosted(self, limit: int) -> bool:
        """Count one more check with a hosted model today, unless the limit is reached."""
        with self.lock:
            used = self.hosted.get(quota_day(), 0)
            if used >= limit:
                return False
            self.hosted[quota_day()] = used + 1
            return True

    def save(self, check_id: str, doc: dict) -> None:
        self.checks[check_id] = json.dumps(doc)

    def load(self, check_id: str) -> dict | None:
        return json.loads(self.checks[check_id]) if check_id in self.checks else None

    def all(self) -> list[tuple[str, dict]]:
        return [(i, json.loads(d)) for i, d in reversed(list(self.checks.items()))]

    def delete(self, check_id: str) -> None:
        self.checks.pop(check_id, None)

    def start(self, info: dict) -> str:
        self.runs.append({"id": str(uuid.uuid4()), "info": info, "calls": []})
        return self.runs[-1]["id"]

    def call(self, run_id: str, record: dict) -> None:
        next(r for r in self.runs if r["id"] == run_id)["calls"].append(record)

    def finish(self, run_id: str, status: str, verdict: str | None, explanation: str) -> None:
        next(r for r in self.runs if r["id"] == run_id).update(
            status=status, verdict=verdict, explanation=explanation)


def outgoing_preview(data: Data, legitimate: list[str], other: list[str], with_model: bool) -> str:
    """What a hosted model would be sent, to show the user before asking."""
    box = Toolbox(data, legitimate, other, (lambda f: [0.0] * len(f)) if with_model else None)
    description = render(box.describe_data()[1], Allowed(), safe=True)
    return "\n\n".join([
        "Instructions:\n" + INSTRUCTIONS,
        "First message:\n" + FIRST_MESSAGE,
        "Description of your data:\n" + json.dumps(description, ensure_ascii=False, indent=2),
        "After that, the results of the tests it asks for: group totals, rates, gaps, and scores for columns. "
        "Groups under 10 people are withheld. No rows and no individual values are sent.",
    ])


class _Investigation:
    def __init__(self, box: Toolbox, recorder, run_id: str, stop: threading.Event, on_step=None) -> None:
        self.on_step = on_step
        self.box, self.recorder, self.run_id, self.stop = box, recorder, run_id, stop
        self.steps: list[Step] = []
        self.shown, self.sent = Allowed(), Allowed()  # to the user, and to the language model
        box.extra_numbers(self.shown)
        box.extra_numbers(self.sent)

    def use(self, tool: str, args: dict, hypothesis: str, reason: str, added: bool = False) -> dict:
        if self.stop.is_set():
            raise _Stopped
        hypothesis, reason = (WITHHELD if unsupported(t, self.sent, self.box.names) else t[:300]
                              for t in (hypothesis, reason))
        limit = MAX_CALLS if added else AGENT_CALLS
        try:
            if len(self.steps) >= limit:
                raise ToolError("No tool calls are left. Call finish.")
            summary, facts = getattr(self.box, tool)(**args)
        except ToolError as error:
            sent = local = {"error": str(error)}
        else:
            local = render(facts, self.shown, safe=False)
            sent = render(facts, self.sent, safe=True)
            self.steps.append(Step(tool, hypothesis, reason, summary, sent, added, local))
            if self.on_step:
                self.on_step(self.steps[-1])
        key = json.dumps([self.box.data.fingerprint, tool, args], sort_keys=True, ensure_ascii=False)
        self.recorder.call(self.run_id, {
            "tool": tool, "args": args, "input_hash": hashlib.sha256(key.encode("utf-8")).hexdigest(),
            "result": local, "sent": sent, "hypothesis": hypothesis, "reason": reason,
            "added_by_fairvision": added, "version": __version__})
        return sent

    def done(self, tool: str) -> bool:
        return any(s.tool == tool for s in self.steps)


def _fixed_tests(work: _Investigation, unfair: bool) -> None:
    box = work.box
    plan = [("compare_rates", "The groups may be approved at different rates.", "Start with what happened.")]
    if box.model is not None:
        plan.append(("flip_field", "The model may use the protected field.", "Change only that and rescore."))
    if box.legitimate:
        plan.append(("match_people", "The groups may simply differ.", "Compare people who are alike."))
    if box.features:
        plan.append(("find_proxies", "Another column may stand in for the field.", "Test what predicts the group."))
    if unfair:
        plan.append(("try_alternatives", "A fairer model may exist.", "Compare candidates on unseen rows."))
    for tool, hypothesis, reason in plan:
        if not work.done(tool):
            work.use(tool, {}, hypothesis, reason)


def _challenge(work: _Investigation) -> None:
    """Make sure the rates were compared and then something tried to explain them away."""
    if not work.done("compare_rates"):
        work.use("compare_rates", {}, "The groups may be approved at different rates.",
                 "Added by FairVision.", added=True)
    order = [s.tool for s in work.steps]
    if any(t in CHALLENGES for t in order[order.index("compare_rates") + 1:]):
        return
    tool = "flip_field" if work.box.model is not None else "match_people" if work.box.legitimate else None
    if tool:
        work.use(tool, {}, "The leading explanation may be wrong.", "Added by FairVision.", added=True)


def _ask(work: _Investigation, llm: LanguageModel) -> str | None:
    """Let the model choose tests. Returns its explanation, or None to use the template."""
    failures = 0

    def describe_data(hypothesis: str, reason: str) -> dict:
        """Column names, types and group totals."""
        return work.use("describe_data", {}, hypothesis, reason)

    def compare_rates(hypothesis: str, reason: str) -> dict:
        """Approval rate per group and the gap."""
        return work.use("compare_rates", {}, hypothesis, reason)

    def flip_field(hypothesis: str, reason: str) -> dict:
        """Change only the protected field and count changed answers. Needs a model."""
        return work.use("flip_field", {}, hypothesis, reason)

    def match_people(hypothesis: str, reason: str) -> dict:
        """The gap among people who are alike on the legitimate columns."""
        return work.use("match_people", {}, hypothesis, reason)

    def find_proxies(hypothesis: str, reason: str) -> dict:
        """Which columns stand in for the protected field."""
        return work.use("find_proxies", {}, hypothesis, reason)

    def neutralise_feature(feature: str, hypothesis: str, reason: str) -> dict:
        """How the gap moves when one column is neutralised."""
        return work.use("neutralise_feature", {"feature": feature}, hypothesis, reason)

    def try_alternatives(hypothesis: str, reason: str) -> dict:
        """Compare candidate models on rows not used to build them."""
        return work.use("try_alternatives", {}, hypothesis, reason)

    def finish(explanation: str) -> str:
        """End the investigation with a short explanation."""
        return explanation

    tools = [describe_data, compare_rates, flip_field, match_people, find_proxies, neutralise_feature,
             try_alternatives]
    agent = Agent(llm.model, instructions=INSTRUCTIONS, output_type=ToolOutput(finish, name="finish"),
                  tools=[Tool(t, sequential=True) for t in tools])

    @agent.output_validator
    def only_returned_numbers(explanation: str) -> str:
        nonlocal failures
        bad = unsupported(explanation, work.sent, work.box.names)
        if not bad:
            return explanation[:1500]
        failures += 1
        if failures < 2:
            raise ModelRetry(f"No tool returned these: {', '.join(bad[:5])}. Rewrite without them.")
        return ""

    out = agent.run_sync(FIRST_MESSAGE, usage_limits=UsageLimits(request_limit=MAX_CALLS + 4)).output
    return out or None


def run(data: Data, legitimate: list[str], other: list[str] = (), model: Model | None = None,
        language_model: LanguageModel | None = None, consent: bool = False, recorder=None,
        stop: threading.Event | None = None, margin: float = MARGIN, replace_with=None,
        on_step=None) -> Result:
    if language_model and language_model.hosted and not consent:
        raise ConsentRequired("Show outgoing_preview() to the user and pass consent=True if they agree.")
    recorder = recorder or MemoryRecorder()
    stop = stop or threading.Event()
    box = Toolbox(data, list(legitimate), list(other), model, replace_with, margin)
    run_id = recorder.start({
        "data": data.fingerprint, "version": __version__, "language_model": language_model and language_model.name,
        "instructions": INSTRUCTIONS if language_model else None, "margin": margin,
        "legitimate": box.legitimate, "features": box.features})
    work = _Investigation(box, recorder, run_id, stop, on_step)

    def stopped() -> Result:
        recorder.finish(run_id, "stopped", None, "")
        return Result(run_id, "stopped", None, work.steps, "", "template", False, work.shown, box.names)

    try:
        if stop.is_set():
            raise _Stopped
        # The verdict comes from the engine on the user's setup. Nothing the agent does can change it.
        checked = check(data, box.legitimate, model=model, margin=margin, replace_with=replace_with)
        finding = checked.finding
        explanation, unavailable = None, False
        if language_model:
            try:
                explanation = _ask(work, language_model)
            except _Stopped:
                raise
            except UsageLimitExceeded:
                pass
            except Exception as error:  # any provider or network failure: carry on without it
                log.warning("%s failed, so the fixed tests ran: %s: %s", language_model.name,
                            type(error).__name__, str(error)[:500])
                unavailable = True
        if language_model is None or unavailable:
            _fixed_tests(work, finding.verdict is Verdict.UNFAIR)
        _challenge(work)
        if stop.is_set():
            raise _Stopped
    except _Stopped:
        return stopped()

    # The template quotes the engine's finding, so its figures count as returned.
    work.shown.add_count(MIN_GROUP)
    if flipped := checked.tests.get("flip"):
        work.shown.add_count(flipped.changed, flipped.scored)
        if flipped.scored:
            work.shown.add_rate(flipped.share)
    # Only numbers are checked in the model's prose, so it could contradict an unfair or unclear verdict.
    if finding.verdict is not Verdict.NO_GAP:
        explanation = None
    source = "language model" if explanation else "template"
    text = explanation or " ".join([finding.statement, *finding.reasons])
    recorder.finish(run_id, "finished", finding.verdict.value, text)
    return Result(run_id, "finished", finding, work.steps, text, source, unavailable, work.shown, box.names)
