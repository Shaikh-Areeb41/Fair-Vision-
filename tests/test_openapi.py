import json
from pathlib import Path

from fairvision.server.app import create_app


def test_the_web_types_were_generated_from_this_api(tmp_path):
    saved = json.loads((Path(__file__).parents[1] / "web" / "openapi.json").read_text(encoding="utf-8"))
    assert saved == create_app(data_dir=tmp_path).openapi(), "regenerate web/openapi.json, then npm run types"
