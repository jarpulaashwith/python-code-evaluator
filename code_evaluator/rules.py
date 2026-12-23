"""Rule metadata and settings used by the analyzer and score."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Rule:
    """A rule's category, severity and scoring weight."""
    category: str
    severity: str
    penalty: int
    description: str

RULES = {
    "R001": Rule("readability", "warning", 2, "Line exceeds configured length."),
    "R002": Rule("readability", "warning", 4, "Public function or class has no docstring."),
    "R003": Rule("readability", "warning", 3, "Public function lacks type annotations."),
    "S001": Rule("structure", "warning", 5, "Control-flow nesting exceeds configured depth."),
    "S002": Rule("structure", "warning", 5, "Estimated complexity exceeds configured threshold."),
    "S003": Rule("structure", "info", 2, "Possibly unused local assignment."),
    "N001": Rule("naming", "info", 2, "Function name does not use snake_case."),
    "N002": Rule("naming", "info", 2, "Class name does not use CapWords."),
    "E001": Rule("errors", "warning", 5, "Bare except catches system exit and keyboard interruptions."),
    "E002": Rule("errors", "error", 100, "Python source could not be parsed."),
    "E003": Rule("errors", "error", 100, "Python source could not be read."),
}
WEIGHTS = {"readability": 40, "structure": 30, "naming": 20, "errors": 10}
