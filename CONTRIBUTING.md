# Contributing

Issues and pull requests are welcome in English or Chinese. Describe the learner's goal, available time, expected behavior and the smallest example that shows the issue. Replace real coursework, private results and identifying details with synthetic examples.

## Design principles

- **Start with evidence.** A plan should end in a check the learner can perform. Include the cost of setup and verification. Record only outcomes the learner reports or demonstrates.
- **Protect the time budget.** Keep the 30–40% buffer and at most two daily goals. Give the learner control over scope changes. Never turn a missed day into automatic catch-up work.
- **Keep each installation portable.** Follow the [Agent Skills specification](https://agentskills.io/specification). Keep the core workflow short, move conditional guidance into references and use the CLI for deterministic calculations and file updates.
- **Respect prior work.** Preserve stable IDs and history. Discuss schema changes and a migration path in the pull request. Keep the outline readable without the CDN.
- **Support both languages.** Update both READMEs for visible changes. Use UTF-8 and include Chinese strings in relevant regression tests.

## Local checks

Fork the project, create a focused branch and work from the repository root. Python 3.9 or later is sufficient. Add a regression test for a bug or a behavioral test for a new feature. Use temporary directories, fixed dates and the standard library.

```sh
python3 -m unittest discover -s tests -v
python3 skills/jit-research-coach/scripts/learning_ops.py validate --workspace examples/riscv-gpu-demo
python3 skills/jit-research-coach/scripts/learning_ops.py render-tree --workspace examples/riscv-gpu-demo --as-of 2026-12-14
git diff --check
git status --short
```

For rendering changes, open the generated HTML locally. Try zoom, collapse, expand and outline view, then reload offline. Check that the Mermaid graph and the HTML report the same snapshot. Generate example files with the CLI and inspect the diff before staging them.

## Submitting changes

Explain what changed for the learner, how to reproduce it and which checks passed. Include a synthetic before-and-after interaction for coaching changes. Flag changes to the file format or CLI explicitly. Contributions are covered by the [MIT license](LICENSE).
