# Working on JIT Research Coach

- Distribute only `skills/jit-research-coach/`. Keep the skill usable when copied by itself. Resolve resources relative to its directory and keep `SKILL.md` within 250 lines.
- Keep the CLI and tests on the Python 3.9 standard library. Emit UTF-8 JSON on success and actionable errors on stderr. Validate before atomic writes. Treat workspace strings as data throughout rendering.
- Keep the state schema, CLI, references and both READMEs consistent. Preserve review history and evidence on edits. Use relative links and synthetic examples.
- Never use a personal workspace for tests. Never commit real notes, private project identifiers, local absolute paths or credentials. The only tracked workspace is the anonymized demo.
- Run these checks from the repository root. Use the fixed date when regenerating the demo so unrelated changes do not alter its snapshot.

```sh
python3 -m unittest discover -s tests -v
python3 skills/jit-research-coach/scripts/learning_ops.py validate --workspace examples/riscv-gpu-demo
python3 skills/jit-research-coach/scripts/learning_ops.py render-tree --workspace examples/riscv-gpu-demo --as-of 2026-12-14
git status --short
```
