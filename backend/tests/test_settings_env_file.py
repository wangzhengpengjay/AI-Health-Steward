import importlib.util
import tempfile
import unittest
from pathlib import Path


def load_update_env_file():
    """Extract and test _update_env_file without requiring full FastAPI/SQLAlchemy stack."""
    import ast, os, re

    src_path = Path(__file__).resolve().parents[1] / "app" / "api" / "routes" / "settings.py"
    source = src_path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    func_node = next(
        n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_update_env_file"
    )
    func_src = ast.get_source_segment(source, func_node)

    class _HTTPException(Exception):
        def __init__(self, status_code, detail):
            self.status_code = status_code
            self.detail = detail
            super().__init__(detail)

    class _Status:
        HTTP_500_INTERNAL_SERVER_ERROR = 500

    ns = {"os": os, "re": re, "Path": Path, "HTTPException": _HTTPException, "status": _Status}
    exec(compile(func_src, str(src_path), "exec"), ns)
    return ns["_update_env_file"]


class TestEnvFileUpdate(unittest.TestCase):
    def test_creates_env_file_when_missing_in_docker_deployment(self):
        _update_env_file = load_update_env_file()
        with tempfile.TemporaryDirectory() as tmp:
            env_path = Path(tmp) / ".env"
            self.assertFalse(env_path.exists())
            _update_env_file(str(env_path), {"TEXT_API_KEY": "sk-test", "TEXT_API_MODEL": "gpt-4o-mini"})
            self.assertTrue(env_path.exists())
            content = env_path.read_text(encoding="utf-8")
            self.assertIn("TEXT_API_KEY=sk-test\n", content)
            self.assertIn("TEXT_API_MODEL=gpt-4o-mini\n", content)

    def test_preserves_existing_lines_and_updates_keys(self):
        _update_env_file = load_update_env_file()
        with tempfile.TemporaryDirectory() as tmp:
            env_path = Path(tmp) / ".env"
            env_path.write_text("# comment\nTEXT_API_KEY=old\nOTHER=keep\n", encoding="utf-8")
            _update_env_file(str(env_path), {"TEXT_API_KEY": "new", "TEXT_API_MODEL": "gpt-4o"})
            content = env_path.read_text(encoding="utf-8")
            self.assertIn("# comment\n", content)
            self.assertIn("TEXT_API_KEY=new\n", content)
            self.assertIn("OTHER=keep\n", content)
            self.assertIn("TEXT_API_MODEL=gpt-4o\n", content)


if __name__ == "__main__":
    unittest.main()
