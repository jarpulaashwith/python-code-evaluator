# Python Code Evaluator

A small, dependency-free static analysis tool for Python students and developers. It explains common readability and maintainability problems with a line number, an actionable message, and a transparent quality score. It reads source files; it **never imports or runs** the code under inspection.

This is intentionally a deterministic, rule-based tool, not an AI model or a replacement for Ruff, Pylint, mypy, or a security scanner.

## Quick start

Requires Python 3.10 or newer. From this repository's folder:

```bash
python app.py sample_code.py
```

Example:

```text
sample_code.py — 82/100
  3:1 R002 [warning] Function 'add' has no docstring.
  3:1 R003 [warning] Function 'add': annotate a, b, return.
  ...
Summary: 1 file(s), average score 82.0/100, 5 finding(s).
```

Scan a project or produce a report:

```bash
python -m code_evaluator path/to/project
python -m code_evaluator sample_code.py --format json --output report.json
python -m code_evaluator sample_code.py --max-line-length 100 --fail-under 80
```

Optional local installation: `python -m pip install .`, then use
`python-code-evaluator sample_code.py`. No runtime packages are required.

## Checks

| Code | Category | What it detects |
| --- | --- | --- |
| R001 | Readability | Long lines (default 88 columns) |
| R002 | Readability | Missing docstrings on public functions/classes |
| R003 | Readability | Missing public function parameter/return type annotations |
| S001 | Structure | Excessive control-flow nesting |
| S002 | Structure | Estimated cyclomatic complexity |
| S003 | Structure | Possibly unused simple local assignments |
| N001 | Naming | Non-snake_case function names |
| N002 | Naming | Non-CapWords class names |
| E001 | Errors | Bare except handlers |
| E002 | Errors | Syntax or parsing errors |
| E003 | Errors | File/encoding read errors |

The report includes physical and nonempty line counts, comment ratio, function
count, maximum nesting and approximate complexity. Use `--format json` to
consume a stable, versioned report schema in a script or CI workflow. Scanning
directories ignores common caches, virtual environments, generated output,
hidden directories, and symlinked files. `--output` creates a new report and
will not overwrite existing files.

### Scoring

The starting score is 100: readability 40, structure 30, naming 20, errors 10.
Each finding subtracts its rule-specific weight (see
[`code_evaluator/rules.py`](code_evaluator/rules.py)); repeated findings for
one rule count at most five times. Category scores are clamped at zero. A
read or parse failure produces zero and exit code 2. This score is a learning
heuristic, not a guarantee of correctness, security, or production quality.

| Exit status | Meaning |
| --- | --- |
| 0 | Analysis completed; no read/parse errors or threshold violation |
| 1 | At least one file scored below `--fail-under` |
| 2 | Bad arguments, read/parse failure, or report-write failure |

### Limitations

- The tool uses the standard-library AST and tokenization. It does not execute code, infer runtime types, or perform whole-program data-flow analysis.
- Complexity and nesting are estimates; the unused-local check is conservative and may miss cases or flag dynamically accessed variables.
- No network calls, uploads, automatic fixes, or vulnerability claims.
- Public type annotation and documentation checks are intentionally simplified.
- Syntax support follows the installed Python version.

## Tests

```bash
python -m unittest discover -s tests -v
```

The suite checks syntax, scoring, annotations, nested scopes, safe static
analysis, encodings, directory scanning and CLI output. A GitHub Actions
workflow is included for Python 3.10–3.13; check its actual run status after
publishing. Tests have been run locally, not claimed as hosted CI results.

## Architecture

- `app.py`: original-compatible CLI entry point.
- `code_evaluator/analyzer.py`: converts source into a Python AST, walks nodes, gathers findings and metrics.
- `code_evaluator/rules.py`: unique rule IDs and scoring metadata.
- `code_evaluator/score_calculator.py`: bounded, explainable category scores.
- `code_evaluator/cli.py`: flags, directory collection and JSON/text reporting.
- `tests/`: regression tests.

See [CONTRIBUTING.md](CONTRIBUTING.md) for development workflow and
[MAINTAINER_GUIDE.md](MAINTAINER_GUIDE.md) to understand and maintain this
project. The current upgrade is an AI-assisted implementation prepared for
the repository owner to review. Licensed under the [MIT License](LICENSE).
