# Maintainer guide (and interview preparation)

## Explain it in one minute

This tool checks Python files without running them. Python's built-in
`ast.parse()` creates a tree of the source code. The analyzer walks that
tree to identify functions, classes and control flow. It also checks line
length and comments. Each finding has a rule ID and severity. The scoring
module calculates a transparent score, and the command line prints a report.

## Trace an actual example

1. Open `sample_code.py`, which contains `def add(a,b):`.
2. Run `python app.py sample_code.py`.
3. R002 reports the missing docstring. R003 reports missing types on a, b
   and the return value.
4. Change the function to:

   ```python
   def add(a: int, b: int) -> int:
       """Return the sum."""
       return a + b
   ```

5. Run the evaluator again. Those two findings should disappear.
6. Run the tests. Review what the other findings mean.

## Interview questions

- Why AST instead of regex? AST understands the syntax structure, rather
  than counting character patterns that can occur inside strings/comments.
- Why no code execution? Static analysis can inspect unknown code without
  triggering its program behavior.
- How is the score calculated? Each rule has a fixed weight, categories
  have caps, and a syntax error invalidates the score.
- What is complexity? It's an approximate count of independent execution
  paths: one baseline plus decision points. This is not a formal proof.
- What could improve? More precise scope tracking, configurable rules,
  better performance for large repositories and integration with linters.

## First tasks for the owner

- Run the CLI and all tests yourself.
- Make the sample change above, then write your own example and test.
- Review the rule table; choose one rule to improve and explain the test.
- Confirm a suitable license only if you have rights to all included code.
- Publish a real release after checking the CI workflow. Keep the repository
  maintained, respond to issues and review contributions from actual users.

The upgrade was generated with AI assistance. Do not describe it as
fully self-authored, widely adopted, or actively maintained until your own
work and real adoption support those claims.
