# JIT Research Coach

[简体中文](README_CN.md) · [See the demo](examples/riscv-gpu-demo/) · [Skill instructions](skills/jit-research-coach/SKILL.md) · [MIT](LICENSE)

**Turn a research assignment into one or two tasks you can finish and verify today.** This bilingual Agent Skill helps students and junior researchers fit engineering and research projects around coursework. It estimates what fits before you commit, identifies what you need to learn next, and saves your place across chats.

## A 90-minute session

> **You** — I have two weeks and six hours a week to compare a RISC-V vector-add trace with a four-lane simulator. I know Python. Where do I start?
>
> **Coach** — You have 7.8 effective hours after a 35% buffer. The full plan looks closer to 10 hours. Can we drop the speed benchmark and deliver a correctness check with one annotated trace in seven hours?
>
> **You, next session** — I only have 1.5 hours today, let's continue.
>
> **Coach** — We have 58 working minutes. First, four minutes of recall. If six elements run on four lanes, which lanes should write on the second pass?
>
> **You** — Lanes 0 and 1. The others are masked.
>
> **Coach** — Right. Spend 20 minutes writing the two expected masks and 30 minutes checking them against the trace. Save the two rows and the comparison result. If you get stuck, search for a short video on “SIMT active mask example”. Leave four minutes to record what happened.

On exam days, give the coach your actual availability. It can shrink or defer the next task without adding catch-up work tomorrow. Use English or Chinese, including “今天只有一个半小时，继续吧。”

## How the skill works

```mermaid
flowchart TD
    A[Goal, deadline, weekly hours] --> B[Map prerequisites and estimate gaps]
    B --> C{Fits after buffer?}
    C -->|No| D[Cut scope or move the deadline]
    D --> B
    C -->|Yes| E[Load state and quiz due topics]
    E --> F["Pick 1–2 verifiable goals and resources"]
    F --> G[Save evidence and render both maps]
    G -->|Next session| E
    G -->|Workload changes| B
```

- **Learn just enough.** Work backward from the deliverable. A `foundation` node needs demonstrated understanding. For a `blackbox`, learn its inputs, outputs and failure modes, then revisit the internals when they block progress.
- **Choose a resource.** Start with a video, then a post, blog or official guide, then an exact chapter or section of a book or manual. Switch to a systematic deep dive when stitching fragments together would take longer.
- **Practice recall.** The coach starts with a 3–5 minute quiz when reviews are due. It saves review outcomes, evidence and next steps in the project workspace.

## Install

Use an Agent Skills client that can run **Python 3.9+** and write to the project. The Python CLI uses only the standard library. Choose one installation method. If the commands still contain a placeholder, substitute the repository owner's GitHub username or organization.

### Skills CLI

From your project, run the following with Node.js 22.20+ and select your client.

```sh
npx skills add zhouyou12343/jit-research-coach
```

### Codex

Paste this request into Codex.

```text
$skill-installer Install https://github.com/zhouyou12343/jit-research-coach/tree/main/skills/jit-research-coach
```

### Manual copy

In a POSIX shell at the root of your project, point `src` at a local clone. Run only the line for your client. You can also symlink the entire skill directory using an absolute source path.

```sh
src="../jit-research-coach/skills/jit-research-coach"
mkdir -p .agents/skills && cp -R "$src" .agents/skills/  # Codex
mkdir -p .claude/skills && cp -R "$src" .claude/skills/  # Claude Code
mkdir -p .cursor/skills && cp -R "$src" .cursor/skills/  # Cursor
```

Start a new chat in your project and ask the agent to use `jit-research-coach` with your goal, deadline, weekly hours and existing skills. Keep using the same project folder to resume.

## Preview and architecture

Explore the [RISC-V / GPU demo](examples/riscv-gpu-demo/) dated **2026-12-14**. It compares a vector-add trace with a four-lane GPU-style simulator using no physical hardware.

| Project file | What to open it for |
| --- | --- |
| [`.jit-coach/learning-state.json`](examples/riscv-gpu-demo/.jit-coach/learning-state.json) | The source of truth for estimates, dependencies, resources, progress and review history |
| [`.jit-coach/roadmap.md`](examples/riscv-gpu-demo/.jit-coach/roadmap.md) | A dashboard and Mermaid graph of prerequisites on GitHub |
| [`.jit-coach/knowledge-tree.html`](examples/riscv-gpu-demo/.jit-coach/knowledge-tree.html) | Download and open locally to zoom and collapse branches. Markmap loads from jsDelivr. Offline, use the outline. |

The [skill](skills/jit-research-coach/SKILL.md) guides conversations using the [pacing rubric](skills/jit-research-coach/references/feasibility-and-pacing.md) and [resource and review protocol](skills/jit-research-coach/references/resource-and-review.md). The [CLI](skills/jit-research-coach/scripts/learning_ops.py) updates [structured state](skills/jit-research-coach/assets/state.schema.json). The coach validates it and regenerates both views at session end. Add `.jit-coach/` to your project's `.gitignore` to keep personal notes out of commits.

## CLI reference

Try a small workspace from the repository root in a POSIX shell.

```sh
ops=skills/jit-research-coach/scripts/learning_ops.py
python3 "$ops" init --workspace study --goal "Check lane masks for the last two elements" --deadline 2030-03-18 --weekly-hours 6
python3 "$ops" upsert-node --workspace study --id mask --title "Predict active lanes" \
  --kind foundation --est-hours 1 --quiz-json '["Which lanes write if only two elements remain?"]'
python3 "$ops" audit --workspace study
python3 "$ops" validate --workspace study
python3 "$ops" render-tree --workspace study
```

Every command requires `--workspace DIR`. All except `validate` accept `--as-of YYYY-MM-DD` in place of the local date. Success writes JSON to stdout. Errors go to stderr with a nonzero exit code.

| Command | Arguments and behavior |
| --- | --- |
| `init` | `--goal TEXT --deadline YYYY-MM-DD --weekly-hours H [--buffer-ratio R]` creates a workspace and refuses to overwrite existing state. The buffer ranges from 0.30 to 0.40 and defaults to 0.35. |
| `replan` | Change one or more of `--goal`, `--deadline`, `--weekly-hours` and `--buffer-ratio` in place. Nodes and review history stay intact. |
| `upsert-node` | `--id ID --title TEXT --kind KIND --est-hours H` adds or updates a `foundation` or `blackbox` node. Use remaining hours for unfinished work. |
| `audit` | Compare remaining estimates with effective hours. Check `cut_hours` or `extension_days` for the size of the shortfall. |
| `due-reviews` | List due and overdue nodes by urgency, with questions and interval indices. |
| `record-review` | `--node-id ID --result pass` advances the schedule. Use `--result fail` to retry in one day. |
| `validate` | Check structure, field values, missing references and cycles. |
| `render-tree` | Regenerate the Mermaid roadmap and Markmap HTML from the same state. |

Node IDs use `[A-Za-z0-9][A-Za-z0-9_-]*`. Optional `upsert-node` fields retain their values when omitted.

- `--parent ID` groups nodes. `--depends-on id1,id2` names prerequisites. Add referenced nodes first, keep both edge types acyclic together and pass an empty string to clear either option.
- `--status` accepts `locked`, `todo` (default), `in_progress` or `mastered`. Use `--notes TEXT` for evidence, blockers and the next step. To park work outside the current scope, use `--status locked --est-hours 0` and explain the decision in the notes.
- `--resources-json` and `--quiz-json` each take a JSON array of strings.

**Feasibility.** Effective hours equal remaining days × weekly hours × (1 − buffer) ÷ 7. The deadline day is excluded. The audit sums all unfinished nodes, including locked ones. At or below capacity the verdict is `FEASIBLE`. Up to 25% over capacity is `TIGHT_NEEDS_SCOPE_CUT`. A larger gap is `HIGH_RISK`.

**Review timing.** Marking a node mastered or recording its first unscheduled pass starts a one-day interval. Further passes advance through 3, 7, 14 and 30 days, capped at 30. Each interval starts on the review date.

## Contribute

Run `python3 -m unittest discover -s tests -v` from the repository root. See [CONTRIBUTING.md](CONTRIBUTING.md) for design principles and submission guidance.
