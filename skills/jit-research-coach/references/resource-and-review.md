# Dependencies, resources and review

## Build the smallest useful tree

Start from the artifact and ask what has to be true for someone else to trust it. For each check, work back to the next missing skill. Stop when the learner can demonstrate it or a tested interface is sufficient. Probe one likely blind spot by asking for a prediction before showing an explanation.

| Node kind | Decision test | Evidence for mastery |
| --- | --- | --- |
| `foundation` | Could a misunderstanding silently invalidate the result, or must the learner defend this concept? | Explain the assumption, predict an unfamiliar case and verify it. |
| `blackbox` | Can a stable interface be used with known inputs, outputs, limits and a cheap independent check? | Run a small example, explain the input/output contract and detect a bad result. |

For a numerical demo, knowing which result serves as the baseline is a foundation. Running the plotting tool can be a black box. If plot scaling changes the conclusion, promote that specific assumption to a foundation and test it. Keep unrelated plotting internals out of scope.

Use `parent` for a broader topic and `depends_on` for prerequisite IDs. A shared skill gets one ID even when several tasks need it. Keep the combined arrows from parent to child and prerequisite to dependent acyclic. For a final integration check that needs all children, make a separate dependent node. A parent groups its children without automatically blocking them.

## Route a lead to the next check

Choose the first suitable source in this order. Prefer the learner's language, accessible formats and matching tool versions. Give one lead and, when useful, a fallback. State what to extract, when to stop and what to try immediately.

1. **Video.** Prefer a short worked demonstration. Pin the relevant time range if verified. Stop once the learner can predict the next step.
2. **Posts, blogs or official docs.** Pick the smallest worked example or named section that resolves the question. Check version-sensitive behavior against the official source.
3. **Books or manuals.** Specify the edition and exact chapter or section, the exercise or example to use, and the stopping point. Avoid whole-book assignments.

Check links, titles, timestamps and section numbers before citing them. If verification is unavailable, label a search query as a lead and include selection criteria. For example, search video for `矩阵乘法 2×2 手算 逐项演示` or `2x2 matrix multiplication worked example`. Spend up to eight minutes finding and watching a single row-by-column calculation. Pause and compute the other entries unaided.

**Systematic deep-dive override.** Switch to one coherent lesson or a precise chapter when the same gap recurs across tasks, short explanations conflict, or stitching fragments together would take longer. Compare the expected search, switching and retry time with the focused lesson and practice time. For example, three more 15-minute searches cost more than a 25-minute section plus a 10-minute independent check. State the reason, time limit and exit test, then return to the deliverable. Count this work inside the daily limit and update the estimate if it spans days.

## Give a 3–5 minute warm-up

1. Run `due-reviews`. Start with the earliest due date. For ties, favor the node that today's work relies on. Skip the warm-up when nothing is due.
2. Use one saved prompt at a time. If the quiz is empty, form a question from the last evidence and save it for reuse. Ask for recall, a prediction or diagnosis without showing the answer. Keep the entire warm-up within five minutes.
3. Wait for an attempt. Use `pass` for an independent answer that meets the node's check. For a misconception or reliance on a substantive hint, use `fail`, give a short correction and propose one smaller check. Record one outcome per assessed node. Leave skipped or unanswered items untouched.
4. Save the result with `record-review --workspace "$WORK" --node-id "$ID" --result pass` or `--result fail`. Use the actual review date, even for late reviews. If the weakness invalidates active work, revisit the node status and pause dependent tasks until the check passes.

| Schedule event | Interval index | Days to next review |
| --- | --- | --- |
| First mastery or first pass without a schedule | 0 | 1 |
| Pass at index 0 | 1 | 3 |
| Pass at index 1 | 2 | 7 |
| Pass at index 2 | 3 | 14 |
| Pass at index 3 or 4 | 4 | 30 |
| Fail at any stage | 0 | 1 |

Intervals are `[1, 3, 7, 14, 30]` days from each attempt. The CLI maintains the history and next date. Never backfill missed days with invented attempts.

> “If every input is zero, what bug could pass our test unnoticed? Give a second input that would expose it.”
>
> “如果输入全是零，哪种错误可能逃过测试？再给一组能暴露这个错误的输入。”
