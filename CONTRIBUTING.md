# Contributing

Contributions are welcome through GitHub issues and pull requests.
The code is licensed under the MIT License.

1. Describe the issue with a small **non-sensitive** Python example and the
   expected versus actual finding.
2. Make a focused change; do not execute the inspected source.
3. Add a regression test showing the issue or desired behavior.
4. Run `python -m unittest discover -s tests -v` from the repository root.
5. Run `python app.py sample_code.py --format json` and inspect the output.
6. Explain the behavior change and limitations in your pull request.

Do not include credentials, private source code or automatically collected
personal data in issue examples. Maintainers should reproduce, review and
test proposed changes before merging, and document any change to the JSON
schema or scoring model.
