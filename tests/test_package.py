import subprocess
import sys
from importlib.metadata import version

import fairvision


def test_version_matches_the_installed_metadata():
    assert fairvision.__version__ == version("fairvision")


def test_command_line_prints_the_version():
    done = subprocess.run(
        [sys.executable, "-m", "fairvision.cli", "--version"],
        capture_output=True, text=True, check=True,
    )
    assert done.stdout.strip() == f"fairvision {fairvision.__version__}"
