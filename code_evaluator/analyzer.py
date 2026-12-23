"""Analyze Python source without importing or executing it."""
import ast
import io
import re
import tokenize
from dataclasses import asdict, dataclass
from pathlib import Path

from .rules import RULES
from .score_calculator import calculate_score

FUNCTION = (ast.FunctionDef, ast.AsyncFunctionDef)
SCOPE = FUNCTION + (ast.ClassDef, ast.Lambda)
CONTROL = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With,
           ast.AsyncWith, ast.Match)
SNAKE = re.compile(r"^[a-z_][a-z0-9_]*$")
CAPWORDS = re.compile(r"^[A-Z][A-Za-z0-9]*$")

@dataclass(frozen=True)
class Issue:
    """A single actionable finding; positions are one-based."""
    code: str
    severity: str
    category: str
    line: int
    column: int
    message: str

@dataclass(frozen=True)
class Settings:
    """Configurable thresholds for a run."""
    max_line_length: int = 88
    max_nesting: int = 3
    max_complexity: int = 10

    def __post_init__(self):
        for key, value in asdict(self).items():
            if not isinstance(value, int) or isinstance(value, bool) or value < 1:
                raise ValueError(f"{key} must be a positive integer")

def finding(code, line, column, message=None):
    """Create a finding using shared rule metadata."""
    rule = RULES[code]
    return Issue(code, rule.severity, rule.category, line, column,
                 message or rule.description)

def local_nodes(node):
    """Yield descendants in one scope, excluding nested definitions."""
    for child in ast.iter_child_nodes(node):
        if not isinstance(child, SCOPE):
            yield child
            yield from local_nodes(child)

def complexity(node):
    """Approximate cyclomatic complexity by counting local branches."""
    count = 1
    for child in local_nodes(node):
        if isinstance(child, (ast.If, ast.For, ast.AsyncFor, ast.While,
                              ast.IfExp, ast.ExceptHandler)):
            count += 1
        elif isinstance(child, ast.BoolOp):
            count += len(child.values) - 1
        elif isinstance(child, ast.comprehension):
            count += 1 + len(child.ifs)
        elif isinstance(child, ast.match_case):
            # An unguarded wildcard is a default, not an additional branch.
            wildcard = isinstance(child.pattern, ast.MatchAs) and child.pattern.pattern is None
            count += int(not wildcard or child.guard is not None)
    return count

def max_depth(node, depth=0):
    """Measure nested control flow in one scope (elif counts as one level)."""
    deepest = depth
    for child in ast.iter_child_nodes(node):
        if isinstance(child, SCOPE):
            continue
        next_depth = depth + int(isinstance(child, CONTROL))
        if isinstance(node, ast.If) and isinstance(child, ast.If) and child in node.orelse:
            next_depth = depth
        deepest = max(deepest, max_depth(child, next_depth))
    return deepest

def missing_annotations(node, method=False):
    """Return missing argument annotations and return annotation names."""
    arguments = [*node.args.posonlyargs, *node.args.args]
    # Method convention only: a free function named 'self' is not exempt.
    if method and arguments and arguments[0].arg in {"self", "cls"}:
        arguments = arguments[1:]
    arguments += node.args.kwonlyargs
    arguments += [arg for arg in (node.args.vararg, node.args.kwarg) if arg]
    missing = [arg.arg for arg in arguments if arg.annotation is None]
    if node.returns is None:
        missing.append("return")
    return missing

def unused_assignments(node):
    """Find simple local assignments with no observed read.

    Conservative heuristic: ignore underscore-prefixed, global and nonlocal
    names, destructuring, attributes, and assignments inside other scopes.
    Reads in nested scopes suppress a finding to avoid closure false positives.
    """
    declarations = set()
    candidates = {}
    for child in local_nodes(node):
        if isinstance(child, (ast.Global, ast.Nonlocal)):
            declarations.update(child.names)
        elif isinstance(child, ast.Assign):
            for target in child.targets:
                if isinstance(target, ast.Name) and not target.id.startswith("_"):
                    candidates.setdefault(target.id, target)
    loads = {item.id for item in ast.walk(node)
             if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Load)}
    return [target for name, target in candidates.items()
            if name not in loads and name not in declarations]


def metrics_for(source):
    """Count physical lines, nonempty lines, and comment-bearing lines."""
    lines = source.splitlines()
    comments = set()
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type == tokenize.COMMENT:
                comments.add(tok.start[0])
    except (tokenize.TokenError, IndentationError):
        pass
    nonempty = sum(bool(line.strip()) for line in lines)
    return {"lines": len(lines), "nonempty_lines": nonempty,
            "comment_lines": len(comments),
            "comment_ratio": round(len(comments) / nonempty, 4) if nonempty else 0.0,
            "functions": 0, "max_complexity": 0, "max_nesting": 0}

def report(path, issues, metrics):
    """Create a JSON-serializable report with deterministic ordering."""
    issues.sort(key=lambda item: (item.line, item.column, item.code))
    score, categories = calculate_score(item.code for item in issues)
    return {"path": str(path), "score": score, "category_scores": categories,
            "metrics": metrics, "issues": [asdict(item) for item in issues]}

def analyze_source(source, path="<string>", settings=None):
    """Analyze a source string and return findings, metrics and score."""
    settings = settings or Settings()
    issues = []
    metrics = metrics_for(source)
    try:
        tree = ast.parse(source, filename=str(path))
    except (SyntaxError, ValueError, RecursionError) as exc:
        line = getattr(exc, "lineno", 1) or 1
        col = getattr(exc, "offset", 1) or 1
        return report(path, [finding("E002", line, col, str(exc))], metrics)
    for number, line in enumerate(source.splitlines(), 1):
        length = len(line.expandtabs(4))
        if length > settings.max_line_length:
            issues.append(finding("R001", number, settings.max_line_length + 1,
                                  f"Line is {length} columns; limit {settings.max_line_length}."))
    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    for node in ast.walk(tree):
        if isinstance(node, FUNCTION):
            metrics["functions"] += 1
            line, col = node.lineno, node.col_offset + 1
            public = not node.name.startswith("_")
            if not SNAKE.fullmatch(node.name):
                issues.append(finding("N001", line, col, f"Function '{node.name}': use snake_case."))
            if public and not ast.get_docstring(node):
                issues.append(finding("R002", line, col, f"Function '{node.name}' has no docstring."))
            if public:
                missing = missing_annotations(node, isinstance(parents.get(node), ast.ClassDef))
                if missing:
                    issues.append(finding("R003", line, col, f"Function '{node.name}': annotate {', '.join(missing)}."))
            cx = complexity(node)
            depth = max_depth(node)
            metrics["max_complexity"] = max(metrics["max_complexity"], cx)
            metrics["max_nesting"] = max(metrics["max_nesting"], depth)
            for target in unused_assignments(node):
                issues.append(finding("S003", target.lineno, target.col_offset + 1,
                                      f"Local '{target.id}' is assigned but not read."))
            if cx > settings.max_complexity:
                issues.append(finding("S002", line, col, f"Function '{node.name}' complexity {cx}; limit {settings.max_complexity}."))
            if depth > settings.max_nesting:
                issues.append(finding("S001", line, col, f"Function '{node.name}' nesting {depth}; limit {settings.max_nesting}."))
        elif isinstance(node, ast.ClassDef):
            line, col = node.lineno, node.col_offset + 1
            if not CAPWORDS.fullmatch(node.name.lstrip("_")):
                issues.append(finding("N002", line, col, f"Class '{node.name}': use CapWords."))
            if not node.name.startswith("_") and not ast.get_docstring(node):
                issues.append(finding("R002", line, col, f"Class '{node.name}' has no docstring."))
        elif isinstance(node, ast.ExceptHandler) and node.type is None:
            issues.append(finding("E001", node.lineno, node.col_offset + 1))
    return report(path, issues, metrics)

def analyze_file(path, settings=None):
    """Read with Python's encoding-cookie rules; never execute source."""
    path = Path(path)
    try:
        with tokenize.open(path) as handle:
            source = handle.read()
    except (OSError, UnicodeError, SyntaxError, LookupError) as exc:
        return report(path, [finding("E003", 1, 1, str(exc))], metrics_for(""))
    return analyze_source(source, path, settings)
