# Coding Standards

## Code Review
Every change to the main branch requires at least one approving review. Reviews should check correctness first, then readability, then style. Small pull requests (under 400 changed lines) get reviewed faster and merge with fewer defects.

## Style & Linting
Python code follows PEP 8 and is formatted with ruff. All public functions carry type hints and a docstring. We prefer explicit over implicit: no bare except clauses, no mutable default arguments, and dataclasses over dictionaries for structured records.

## Branching & Commits
We use trunk-based development: short-lived feature branches merged via squash-and-merge. Commit messages use the imperative mood ("add", "fix", "remove") and reference the ticket ID. Force-pushing to shared branches is prohibited.