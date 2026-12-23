"""Regression tests for parsing, rules, scoring and CLI behavior."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from code_evaluator.analyzer import Settings, analyze_file, analyze_source
from code_evaluator.cli import collect_paths
from code_evaluator.score_calculator import calculate_score

ROOT = Path(__file__).resolve().parents[1]

def codes(result):
    return [issue["code"] for issue in result["issues"]]

class AnalyzerTests(unittest.TestCase):
    def test_clean_function(self):
        result = analyze_source('def add(a: int, b: int) -> int:\n    """Return sum."""\n    return a + b\n')
        self.assertEqual(result["score"], 100)
        self.assertEqual(result["issues"], [])

    def test_missing_documentation_and_types(self):
        result = analyze_source("def add(a, b):\n    return a + b\n")
        self.assertEqual(codes(result), ["R002", "R003"])
        self.assertEqual(result["score"], 93)

    def test_async_and_keywords(self):
        result = analyze_source('async def handle(x: int, /, *, flag, **kwargs) -> None:\n    """Handle."""\n    pass\n')
        self.assertIn("flag, kwargs", result["issues"][0]["message"])

    def test_private_function_not_penalized_for_docs(self):
        self.assertEqual(codes(analyze_source("def _helper(x):\n    return x\n")), [])

    def test_instance_self_and_class_cls_are_exempt(self):
        source = 'class Example:\n    """Example."""\n    def handle(self, x: int) -> int:\n        """Return x."""\n        return x\n    @classmethod\n    def build(cls) -> None:\n        """Build."""\n        pass\n'
        self.assertEqual(codes(analyze_source(source)), [])

    def test_self_in_free_function_is_not_exempt(self):
        result = analyze_source('def example(self) -> None:\n    """Demo."""\n    pass\n')
        self.assertIn("self", result["issues"][0]["message"])

    def test_naming(self):
        result = analyze_source('class bad_class:\n    """Demo."""\n    pass\ndef badName() -> None:\n    """Demo."""\n    pass\n')
        self.assertEqual(codes(result), ["N002", "N001"])

    def test_line_length_configurable(self):
        result = analyze_source("x = '123456789'\n", settings=Settings(max_line_length=10))
        self.assertIn("R001", codes(result))

    def test_complexity(self):
        source = 'def choose(a: int, b: int) -> int:\n    """Choose."""\n    if a and b:\n        return 1\n    return 0\n'
        result = analyze_source(source, settings=Settings(max_complexity=2))
        self.assertEqual(result["metrics"]["max_complexity"], 3)
        self.assertIn("S002", codes(result))

    def test_nesting(self):
        source = 'def choose(x: int) -> int:\n    """Choose."""\n    for i in range(x):\n        if i:\n            while i:\n                return i\n    return 0\n'
        result = analyze_source(source, settings=Settings(max_nesting=2))
        self.assertEqual(result["metrics"]["max_nesting"], 3)
        self.assertIn("S001", codes(result))

    def test_elif_not_nested(self):
        source = 'def choose(x: int) -> int:\n    """Choose."""\n    if x == 1:\n        return 1\n    elif x == 2:\n        return 2\n    return 0\n'
        self.assertEqual(analyze_source(source)["metrics"]["max_nesting"], 1)

    def test_nested_scope_counted_separately(self):
        source = 'def outer() -> None:\n    """Outer."""\n    def inner(x: int) -> int:\n        """Inner."""\n        if x:\n            return x\n        return 0\n'
        self.assertEqual(analyze_source(source)["metrics"]["max_complexity"], 2)

    def test_unused_local(self):
        source = 'def example() -> int:\n    """Demo."""\n    unused = 5\n    used = 4\n    return used\n'
        findings = analyze_source(source)["issues"]
        self.assertEqual([item["code"] for item in findings], ["S003"])
        self.assertIn("unused", findings[0]["message"])

    def test_unused_ignores_closures_globals_and_underscores(self):
        source = 'def outer() -> None:\n    """Outer."""\n    global shared\n    shared = 1\n    _ignored = 2\n    captured = 3\n    def _inner():\n        return captured\n    _inner()\n'
        self.assertNotIn("S003", codes(analyze_source(source)))

    def test_bare_except(self):
        self.assertIn("E001", codes(analyze_source("try:\n    pass\nexcept:\n    pass\n")))

    def test_syntax_error(self):
        result = analyze_source("def broken(:")
        self.assertEqual(codes(result), ["E002"])
        self.assertEqual(result["score"], 0)

    def test_file_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(codes(analyze_file(Path(temp)/"missing.py")), ["E003"])

    def test_encoding_cookie(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"encoded.py"
            path.write_bytes(b"# coding: latin-1\nx = 'caf\xe9'\n")
            self.assertEqual(analyze_file(path)["score"], 100)

    def test_comments_ignore_string_hashes(self):
        result = analyze_source('x = "# inside string"\n# comment\n\n')
        self.assertEqual(result["metrics"]["comment_lines"], 1)
        self.assertEqual(result["metrics"]["comment_ratio"], 0.5)

    def test_empty_source(self):
        result = analyze_source("")
        self.assertEqual(result["score"], 100)
        self.assertEqual(result["metrics"]["comment_ratio"], 0)

    def test_score_clamped(self):
        score, categories = calculate_score(["R002"]*40 + ["R003"]*40 + ["R001"]*40)
        self.assertEqual(categories["readability"], 0)
        self.assertTrue(0 <= score <= 100)

class CLITests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT/"app.py"), *map(str,args)],
                              capture_output=True, text=True, cwd=ROOT)

    def test_json_output(self):
        result = self.run_cli("sample_code.py", "--format", "json")
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(data["schema_version"], 1)
        self.assertEqual(data["files"][0]["score"], 82)

    def test_threshold(self):
        self.assertEqual(self.run_cli("sample_code.py", "--fail-under", "90").returncode, 1)
        self.assertEqual(self.run_cli("sample_code.py", "--fail-under", "80").returncode, 0)

    def test_read_error_exit(self):
        self.assertEqual(self.run_cli("missing.py").returncode, 2)

    def test_folder_discovery_and_deduplication(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/"one.py").touch()
            (root/"two.py").touch()
            (root/".venv").mkdir()
            (root/".venv"/"ignore.py").touch()
            self.assertEqual(len(collect_paths([root, root/"one.py"])), 2)

    def test_report_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"report.json"
            result = self.run_cli("sample_code.py", "--output", path, "--format", "json")
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(path.read_text())["schema_version"], 1)
            self.assertEqual(self.run_cli("sample_code.py", "--output", path).returncode, 2)

    def test_never_executes_code(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"unsafe.py"
            marker = Path(temp)/"unexpected.txt"
            path.write_text(f"open({str(marker)!r}, 'w').write('bad')\n")
            self.assertEqual(self.run_cli(path).returncode, 0)
            self.assertFalse(marker.exists())

    def test_module_entry_point_matches(self):
        result = subprocess.run([sys.executable, "-m", "code_evaluator", "sample_code.py"],
                                capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(result.stdout, self.run_cli("sample_code.py").stdout)

    def test_invalid_threshold(self):
        self.assertEqual(self.run_cli("sample_code.py", "--fail-under", "110").returncode, 2)

if __name__ == "__main__":
    unittest.main()
