"""Loads a Lambda's handler.py as a uniquely-named module.

Every Lambda source file is named handler.py, so a plain sys.path insert +
`import handler` collides across test modules (Python caches the first one
under sys.modules["handler"] and every later test silently reuses it).
Loading via importlib.util with a name derived from the Lambda's directory
avoids that collision.
"""
import importlib.util
from pathlib import Path

LAMBDA_SRC = Path(__file__).resolve().parents[2] / "lambda_src"


def load_handler(lambda_dir_name: str):
    module_name = f"{lambda_dir_name}_handler"
    path = LAMBDA_SRC / lambda_dir_name / "handler.py"
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
