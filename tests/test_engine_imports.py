import ast
import pathlib

ALLOWED = {
    "__future__", "dataclasses", "difflib", "enum", "hashlib", "itertools", "pathlib", "typing", "collections", "math",
    "numpy", "pandas", "scipy", "sklearn", "fairlearn",
}


def test_engine_imports_no_web_database_or_language_model_code():
    files = list(pathlib.Path("fairvision/engine").glob("*.py"))
    assert len(files) > 8
    for file in files:
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                names = [node.module]
            else:
                continue
            for name in names:
                assert name.split(".")[0] in ALLOWED or name.startswith("fairvision.engine"), f"{file}: {name}"
