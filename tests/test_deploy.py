"""deploy/deploy.sh against a real git repository, with docker and curl replaced by stubs."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(sys.platform == "win32" or not shutil.which("flock"), reason="needs Linux")
SCRIPT = Path(__file__).parents[1] / "deploy" / "deploy.sh"


def git(folder, *args):
    return subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def server(tmp_path):
    origin, clone, bin_ = tmp_path / "origin", tmp_path / "server", tmp_path / "bin"
    origin.mkdir(), bin_.mkdir()
    git(origin, "init", "-q", "-b", "main")
    git(origin, "config", "user.email", "t@example.com")
    git(origin, "config", "user.name", "t")
    (origin / "deploy").mkdir()
    shutil.copy(SCRIPT, origin / "deploy" / "deploy.sh")
    git(origin, "add", "-A"), git(origin, "commit", "-qm", "one")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True)
    (clone / ".env").write_text("POSTGRES_PASSWORD=x\n")
    # docker fails when the checked-out tree contains a file called "broken".
    (bin_ / "docker").write_text('#!/bin/sh\necho "$@" >> "$LOG"\ncase "$*" in *" up "*) [ ! -e broken ];; esac\n')
    (bin_ / "curl").write_text('#!/bin/sh\nprintf \'{"workflow_runs":[{"conclusion":"%s"}]}\' "$CI"\n')
    for stub in bin_.iterdir():
        stub.chmod(0o755)

    def deploy(ci="success"):
        env = {**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "LOG": str(tmp_path / "docker.log"), "CI": ci}
        return subprocess.run(["bash", "deploy/deploy.sh"], cwd=clone, env=env, capture_output=True, text=True)

    def commit(name):
        (origin / name).write_text("x")
        git(origin, "add", "-A"), git(origin, "commit", "-qm", name)
        return git(origin, "rev-parse", "HEAD")

    deploy.commit, deploy.head = commit, lambda: git(clone, "rev-parse", "HEAD")
    deploy.starts = lambda: (tmp_path / "docker.log").read_text().count(" up ") if (tmp_path / "docker.log").exists() else 0
    return deploy


def test_a_commit_is_deployed_once(server):
    sha = server.commit("feature")
    assert server().returncode == 0
    assert server.head() == sha
    assert server().returncode == 0
    assert server.starts() == 1


@pytest.mark.parametrize("ci", ["failure", ""])
def test_nothing_is_deployed_until_ci_passes(server, ci):
    before = server.head()
    server.commit("feature")
    assert server(ci).returncode == 0
    assert server.head() == before
    assert server.starts() == 0


def test_a_broken_commit_is_rolled_back_and_not_retried(server):
    good = server.commit("good")
    assert server().returncode == 0
    server.commit("broken")
    assert server().returncode != 0
    assert server.head() == good
    assert server.starts() == 3  # good, broken, good again
    assert server().returncode == 0
    assert server.starts() == 3
