import re

SNAKE_CASE_RE = re.compile(r"^[a-z_][a-z0-9_]*$")
CAMEL_CASE_RE = re.compile(r"^[A-Z][a-zA-Z0-9]+$")

MAX_LINE_LENGTH = 80
MAX_NESTING_HINT = 3
MAX_FUNCTIONS_HINT = 12

WEIGHTS = {
    'readability': 40,
    'structure': 30,
    'naming': 20,
    'errors': 10
}

COMMON_SHORT_NAMES = {'i','j','k','x','y','z','a','b','c'}
