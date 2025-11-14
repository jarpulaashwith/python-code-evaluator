# AI-Based Code Quality Checker (Python)

A lightweight, rule-based code quality checker for Python files. It analyzes a Python source file for readability, structure, naming conventions, and potential issues and then produces a score and human-friendly suggestions.

## Features
- Detects missing docstrings and type hints
- Flags long lines (>80 chars)
- Counts comments vs code
- Estimates nesting depth and cyclomatic complexity
- Simple unused variable detection (basic)
- Suggests improvements and gives a score out of 100

## Project Structure
```
AI_Code_Quality_Checker_Project/
├── app.py
├── analyzer.py
├── rules.py
├── score_calculator.py
├── sample_code.py
├── requirements.txt
└── README.md
```

## How to run
python app.py sample_code.py
