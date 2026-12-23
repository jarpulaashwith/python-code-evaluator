"""Command-line entry point for the Python Code Evaluator."""
import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .analyzer import Settings, analyze_file

SKIP_DIRS = {".git", ".venv", "venv", "env", "__pycache__", "build", "dist", ".tox", ".mypy_cache", ".pytest_cache"}

def positive(value):
    """Parse a positive integer CLI option."""
    result = int(value)
    if result < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return result

def collect_paths(values):
    """Collect Python paths recursively, ignoring generated trees and symlinks."""
    found = {}
    for raw in values:
        path = Path(raw)
        if path.is_dir():
            for file in sorted(path.rglob("*.py")):
                if file.is_symlink() or not file.is_file():
                    continue
                relative = file.relative_to(path)
                if set(relative.parts[:-1]) & SKIP_DIRS:
                    continue
                if any(part.startswith(".") for part in relative.parts[:-1]):
                    continue
                found.setdefault(file.resolve(), file)
        elif path.suffix.lower() == ".py":
            found.setdefault(path.resolve(), path)
        else:
            raise ValueError(f"Expected a .py file or directory: {raw}")
    if not found:
        raise ValueError("No Python files found.")
    return sorted(found.values(), key=str)

def render_text(reports):
    """Render a deterministic human-readable report."""
    output = []
    for entry in reports:
        output.append(f"{entry['path']} — {entry['score']}/100")
        for issue in entry["issues"]:
            output.append(f"  {issue['line']}:{issue['column']} {issue['code']} "
                          f"[{issue['severity']}] {issue['message']}")
        if not entry["issues"]:
            output.append("  No findings.")
        output.append(f"  {entry['metrics']['lines']} lines, "
                      f"{entry['metrics']['functions']} functions")
    average = round(sum(item["score"] for item in reports) / len(reports), 1)
    output.append(f"Summary: {len(reports)} file(s), average score {average}/100, "
                  f"{sum(len(item['issues']) for item in reports)} finding(s).")
    return "\n".join(output)

def main(argv=None):
    """Analyze selected files and return a documented exit code."""
    parser = argparse.ArgumentParser(description="Static Python code quality checker")
    parser.add_argument("paths", nargs="+", help="Python files or directories")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--output", type=Path, help="write the report to a new file")
    parser.add_argument("--max-line-length", type=positive, default=88)
    parser.add_argument("--max-nesting", type=positive, default=3)
    parser.add_argument("--max-complexity", type=positive, default=10)
    parser.add_argument("--fail-under", type=int, choices=range(101), metavar="0..100",
                        help="exit 1 if any file falls below this score")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    try:
        paths = collect_paths(args.paths)
        settings = Settings(args.max_line_length, args.max_nesting, args.max_complexity)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    records = [analyze_file(path, settings) for path in paths]
    if args.format == "json":
        output = json.dumps({"schema_version": 1, "files": records}, indent=2, ensure_ascii=False)
    else:
        output = render_text(records)
    if args.output:
        try:
            with args.output.open("x", encoding="utf-8") as handle:
                handle.write(output + "\n")
        except OSError as exc:
            print(f"Unable to write report: {exc}", file=sys.stderr)
            return 2
    else:
        print(output)
    if any(issue["severity"] == "error" for record in records for issue in record["issues"]):
        return 2
    if args.fail_under is not None and any(record["score"] < args.fail_under for record in records):
        return 1
    return 0
