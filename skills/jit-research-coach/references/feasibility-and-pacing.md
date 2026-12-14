# Feasibility and pacing

## Estimate the capability gap

Ask the learner to show the smallest comparable thing they can already do. Use a short prediction, explanation or test if the answer is uncertain. Build an estimate for each piece of the deliverable.

| Evidence today | What to budget |
| --- | --- |
| Can perform and explain the check unaided | Record the evidence. Count any new integration or reporting separately. |
| Can reproduce an example with hints | Allow time for an independent variation and a check of the result. |
| Has only seen the concept | Include a focused explanation, worked example, independent attempt and feedback. |
| Unknown environment, data or method | Start with a small trial that can expose a blocker. Give a range and use the cautious end until the trial replaces the estimate. |

For each unfinished node, `est_hours` means **remaining hours of focused effort**. Count setup, review, debugging, integration and final verification once. If a parent summarizes children, assign it only its own work. Check calendar constraints such as lab access separately. A feasible total cannot resolve a missing prerequisite or a closed lab.

## Compare demand with capacity

Use weekly hours actually free after classes, fixed deadlines, sleep and other commitments. Reserve 30–40% of that time for interruptions and underestimated work. Use 35% by default and favor 40% in a volatile week. Apply the discount once to availability.

```text
days      = max(0, deadline - local_today)           # calendar days before the deadline
capacity  = days × weekly_hours / 7 × (1 - buffer_ratio)
demand    = sum(est_hours for all unfinished nodes)  # includes locked nodes
shortfall = max(0, demand - capacity)
```

| Condition | Audit verdict | Coaching response |
| --- | --- | --- |
| Demand ≤ capacity | `FEASIBLE` | Verify that estimates cover the deliverable. An empty tree proves nothing about the scope. |
| Capacity < demand ≤ 1.25 × capacity | `TIGHT_NEEDS_SCOPE_CUT` | Identify the smallest optional part that saves at least the shortfall. |
| Demand > 1.25 × capacity | `HIGH_RISK` | Pause expansion. Propose a demonstrable MVP and show what extension the full scope would need. |

With zero capacity, any unfinished effort is high risk. To translate a shortfall into extra calendar days at the same pace, round `7 × shortfall / (weekly_hours × (1 − buffer_ratio))` up. If no time is available, agree on a new window first.

**Worked decision.** In 14 days at 10 hours/week and a 35% buffer, 13 focused hours are available. A 16-hour plan is tight. Keeping one reproducible experiment, its baseline and a results table while deferring a four-hour parameter sweep leaves 12 hours. Keeping all 16 hours takes four extra calendar days. Confirm the acceptable deliverable before changing scope.

Start cuts with duplicate comparisons, scale, polish or internals that can be safely treated as a black box. Protect the core acceptance test. Show the learner `cut_hours`, `extension_days` and the test that survives the cut.

For an agreed change, use `replan --workspace "$WORK"` with the changed flags (`--goal`, `--weekly-hours`, `--deadline` or `--buffer-ratio`). This preserves the existing nodes. Re-estimate the agreed work separately.

- Ordinary `locked` nodes still count. For an optional item explicitly moved outside the deliverable, use `upsert-node` with `--status locked --est-hours 0`. Preserve its prior estimate, rationale and condition for resuming in `--notes`.
- Check all dependents. If a required test still needs the item, keep its cost or find a substitute that passes the same test. Revisit each deferred node's estimate before resuming it.
- Run `audit` again. Report risks the numeric estimate misses, including any fixed dates that precede the deadline.

## Daily limit, overload circuit breaker and guilt-free rescheduling

Use `floor(available_minutes × (1 − buffer_ratio))` as the total planned minutes. Include the warm-up, resource time and saving progress. For 90 free minutes at 35%, a possible plan uses 4 minutes for recall, 10 for a demonstration, 40 to reproduce it with a new input and 4 to record the result. This is one goal.

For each of at most two goals, name the output, check and stopping point. “By minute 54, compare four predicted outputs with the program's results and mark every mismatch” qualifies. “Study the architecture” needs a smaller target.

- If the user adds a third goal or booked time exceeds the limit, name the conflict and offer a swap. Keep the buffer intact.
- At a time limit, save the smallest observation that explains the blocker. Stop expanding the task. After repeated overruns, use the observed pace to revise remaining estimates.
- When an exam, illness or fatigue changes the day, drop the optional goal first. Offer one smaller check, review alone, or rest. Move the next action to the next available window. Avoid compensating with longer days.
- For a temporary loss of hours, compare the reduced calendar with the standard audit. A single short day need not change the long-term weekly pace. If weeks change, re-estimate sustainable availability with the learner and revise the plan.

> “The lab report takes priority today. Save the failing input and stop there. Next session we'll trace just that case. The extra comparison can wait.”
>
> “今天先交课程报告。把出错的输入记下来就可以收工了。下次只跟踪这一例，额外对照实验可以后移。”
