#!/usr/bin/env python3
"""Manage a local JIT research workspace. All successful commands emit JSON."""

import argparse
import html
import json
import math
import os
import re
import sys
import tempfile
from datetime import date, timedelta
from fractions import Fraction
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from string import Template

KINDS = ("foundation", "blackbox")
STATUSES = ("locked", "todo", "in_progress", "mastered")
INTERVALS = (1, 3, 7, 14, 30)
VERDICTS = ("FEASIBLE", "TIGHT_NEEDS_SCOPE_CUT", "HIGH_RISK")
STATE_FILE = "learning-state.json"
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def parse_date(value, field="date"):
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() == value:
            return parsed
    except (TypeError, ValueError):
        pass
    raise ValueError(f"{field} must be a calendar date in YYYY-MM-DD format")


def check_path(path, directory=False):
    """Reject links (including broken links), junctions and special files."""
    require(not path.is_symlink() and path.resolve() == path, f"Unsafe link at {path}")
    if path.exists():
        if directory:
            require(path.is_dir(), f"Expected a directory at {path}")
        else:
            require(path.is_file(), f"Expected a regular file at {path}")


def coach_dir(workspace):
    require(workspace.strip(), "Provide a project directory with --workspace")
    root = Path(workspace).expanduser().resolve()
    require(root != root.parent and root.name.lower() != ".jit-coach",
            "Use a project directory as --workspace, outside .jit-coach")
    check_path(root, directory=True)
    folder = root / ".jit-coach"
    check_path(folder, directory=True)
    check_path(folder / STATE_FILE)
    return folder


def atomic_write(path, text):
    """Stage beside the target so replacement stays on one filesystem."""
    temp = tempfile.NamedTemporaryFile(
        dir=path.parent, prefix=f".{path.name}.", mode="w",
        encoding="utf-8", newline="\n", delete=False,
    )
    try:
        with temp:
            temp.write(text)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def fields(obj, names, where):
    require(isinstance(obj, dict), f"{where} must be an object")
    expected = set(names.split())
    missing = expected - obj.keys()
    extra = obj.keys() - expected
    require(not missing, f"{where} missing fields {sorted(missing)}")
    require(not extra, f"{where} unknown fields {sorted(extra)}")


def number(value, field):
    require(type(value) in (float, int) and math.isfinite(value) and value >= 0,
            f"{field} must be a finite nonnegative number")
    return value


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def daily_capacity(state):
    weekly = number(state["weekly_hours"], "weekly_hours")
    buffer = number(state["buffer_ratio"], "buffer_ratio")
    require(0 < weekly <= 168, "weekly_hours must be greater than 0 and at most 168")
    require(0.30 <= buffer <= 0.40, "buffer_ratio must be between 0.30 and 0.40")
    return Fraction(str(weekly)) * (1 - Fraction(str(buffer))) / 7


def validate_review(node, key):
    index = node["interval_index"]
    require(type(index) is int and 0 <= index < len(INTERVALS),
            f"{key} interval_index must be 0 through 4")
    due = node["next_review_date"]
    if due is not None:
        parse_date(due, f"{key} next_review_date")
    history = node["review_history"]
    require(isinstance(history, list), f"{key} review_history must be an array")
    previous = None
    for entry in history:
        fields(entry, "date result interval_days", f"{key} review")
        when = parse_date(entry["date"], f"{key} review date")
        require(previous is None or previous <= when, f"{key} reviews out of order")
        require(entry["result"] in ("pass", "fail"), f"{key} invalid review result")
        days = entry["interval_days"]
        require(type(days) is int and days in INTERVALS, f"{key} invalid interval_days")
        if entry["result"] == "fail":
            require(days == 1, f"{key} failed review must reset to one day")
        previous = when
    if history:
        require(history[-1]["interval_days"] == INTERVALS[index] and
                due == (previous + timedelta(days=INTERVALS[index])).isoformat(),
                f"{key} review schedule disagrees with last attempt")


def validate(state):
    fields(state, "schema_version created_on goal deadline weekly_hours buffer_ratio "
                  "feasibility nodes", "state")
    require(type(state["schema_version"]) is int and state["schema_version"] == 1,
            "Expected schema_version 1")
    parse_date(state["created_on"], "created_on")
    parse_date(state["deadline"], "deadline")
    require(nonblank(state["goal"]), "Provide a nonempty goal")
    daily_capacity(state)
    report = state["feasibility"]
    fields(report, "as_of verdict remaining_days effective_hours estimated_hours "
                   "cut_hours extension_days", "feasibility")
    parse_date(report["as_of"], "feasibility.as_of")
    require(report["verdict"] in VERDICTS, "Invalid feasibility verdict")
    for name in ("remaining_days", "extension_days"):
        require(type(report[name]) is int and report[name] >= 0,
                f"{name} must be a nonnegative integer")
    for name in ("effective_hours", "estimated_hours", "cut_hours"):
        number(report[name], name)

    require(isinstance(state["nodes"], list), "nodes must be an array")
    graph = {}
    for i, node in enumerate(state["nodes"]):
        fields(node, "id title kind est_hours status parent depends_on resources quiz "
                     "notes interval_index next_review_date review_history", f"nodes[{i}]")
        key = node["id"]
        require(nonblank(key) and ID.fullmatch(key), f"nodes[{i}] invalid ID, use {ID.pattern}")
        require(key not in graph, f"Duplicate node ID {key}")
        require(nonblank(node["title"]), f"{key} needs a title")
        require(node["kind"] in KINDS, f"{key} invalid kind")
        require(node["status"] in STATUSES, f"{key} invalid status")
        require(isinstance(node["notes"], str), f"{key} notes must be text")
        number(node["est_hours"], f"{key} est_hours")
        for name in ("resources", "quiz", "depends_on"):
            items = node[name]
            require(isinstance(items, list) and all(map(nonblank, items)),
                    f"{key} {name} must be an array of nonempty strings")
        deps = set(node["depends_on"])
        require(len(deps) == len(node["depends_on"]), f"{key} duplicate prerequisite")
        if node["parent"] is not None:
            require(nonblank(node["parent"]), f"{key} invalid parent")
            deps.add(node["parent"])
        graph[key] = deps
        validate_review(node, key)

    for key, deps in graph.items():
        missing = deps - graph.keys()
        require(not missing, f"{key} refers to missing parent or prerequisite {sorted(missing)}")
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as exc:
        raise ValueError("Dependency cycle " + " -> ".join(exc.args[1])) from exc


def audit(state, as_of):
    """Use exact decimal fractions for boundaries and whole-day extensions."""
    days = max(0, (parse_date(state["deadline"], "deadline") - as_of).days)
    daily = daily_capacity(state)
    available = days * daily
    estimate = sum(Fraction(str(n["est_hours"])) for n in state["nodes"]
                   if n["status"] != "mastered")
    cut = max(0, estimate - available)
    if estimate <= available:
        verdict = "FEASIBLE"
    elif 4 * estimate <= 5 * available:
        verdict = "TIGHT_NEEDS_SCOPE_CUT"
    else:
        verdict = "HIGH_RISK"
    return {
        "as_of": as_of.isoformat(), "remaining_days": days,
        "effective_hours": round(float(available), 2),
        "estimated_hours": round(float(estimate), 2),
        "verdict": verdict, "cut_hours": math.ceil(100 * cut) / 100,
        "extension_days": math.ceil(cut / daily),
    }


def due_reviews(state, as_of):
    return sorted((n for n in state["nodes"] if n["next_review_date"]
                   and n["next_review_date"] <= as_of.isoformat()),
                  key=lambda n: (n["next_review_date"], n["id"]))


def upsert_node(state, args, as_of):
    node = next((n for n in state["nodes"] if n["id"] == args.id), None)
    if node is None:
        node = {
            "id": args.id, "parent": None, "depends_on": [], "status": "todo",
            "resources": [], "quiz": [], "notes": "", "interval_index": 0,
            "next_review_date": None, "review_history": [],
        }
        state["nodes"].append(node)
    node.update(title=args.title, kind=args.kind, est_hours=number(args.est_hours, "est_hours"))
    if args.parent is not None:
        node["parent"] = args.parent or None
    if args.depends_on is not None:
        node["depends_on"] = [s.strip() for s in args.depends_on.split(",")] if args.depends_on else []
    for field in ("resources", "quiz"):
        raw = getattr(args, field + "_json")
        if raw is not None:
            try:
                node[field] = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"--{field}-json expects a JSON array of strings ({exc})") from exc
    if args.notes is not None:
        node["notes"] = args.notes
    if args.status is not None:
        node["status"] = args.status
        if args.status == "mastered" and node["next_review_date"] is None:
            node["next_review_date"] = (as_of + timedelta(days=INTERVALS[0])).isoformat()
    return node


def record_review(state, key, result, as_of):
    node = next((n for n in state["nodes"] if n["id"] == key), None)
    require(node is not None, f"Unknown node ID {key}")
    index = 0
    if result == "pass" and node["next_review_date"] is not None:
        index = min(node["interval_index"] + 1, len(INTERVALS) - 1)
    days = INTERVALS[index]
    node["interval_index"] = index
    node["next_review_date"] = (as_of + timedelta(days=days)).isoformat()
    node["review_history"].append({
        "date": as_of.isoformat(), "result": result, "interval_days": days,
    })
    return node


def plain(text):
    return " ".join(text.split())


def mermaid_label(text):
    # Mermaid uses #NN; entities. Keep graph syntax and fence markers out of labels.
    return re.sub(r'["<>#&\x60\\]', lambda m: f"#{ord(m[0])};", plain(text))


def roadmap(state, report, progress, due):
    nodes = state["nodes"]
    goal = re.sub(r"([\\\x60*_\[\]|~])", r"\\\1", html.escape(plain(state["goal"])))
    lines = [
        f"# {goal}", "",
        "As of | Deadline | Feasibility | Mastered | Reviews due",
        "--- | --- | --- | --- | ---",
        f'{report["as_of"]} | {state["deadline"]} | {report["verdict"]} | {progress} | {len(due)}',
        "",
        f'{report["estimated_hours"]:g} h remaining / {report["effective_hours"]:g} h available.',
        "",
        "Solid arrows mark prerequisites. Dotted lines group topics. "
        "Amber outlines flag reviews due.", "",
        "```mermaid", "flowchart TD",
        "    classDef foundation fill:#eff6ff,stroke:#4474bb,color:#172554",
        "    classDef blackbox fill:#f5f3ff,stroke:#7654bc,color:#43237a,stroke-dasharray:5 3",
        "    classDef mastered fill:#d1fae5,color:#064e3b",
        "    classDef in_progress fill:#cbe7ff,color:#103f79,stroke-width:3px",
        "    classDef due_review stroke:#d97706,stroke-width:4px",
    ]
    names = {n["id"]: f"n{i}" for i, n in enumerate(nodes)}
    if not nodes:
        lines.append('    start["Add the first knowledge node"]')
    for node in nodes:
        key = node["id"]
        name = names[key]
        label = mermaid_label(node["title"])
        status = node["status"]
        kind = node["kind"]
        text = f"{label} · {kind} · {status.replace('_', ' ')}"
        if key in due:
            text += " · review due"
        lines.append(f'    {name}["{text}"]')
        lines.append(f"    class {name} {kind}")
        if status in ("mastered", "in_progress"):
            lines.append(f"    class {name} {status}")
        if key in due:
            lines.append(f"    class {name} due_review")
    for node in nodes:
        target = names[node["id"]]
        parent = node["parent"]
        if parent and parent not in node["depends_on"]:
            lines.append(f"    {names[parent]} -.-> {target}")
        for source in node["depends_on"]:
            lines.append(f"    {names[source]} --> {target}")
    lines.extend(["```", ""])
    return "\n".join(lines)


def make_outline(nodes, due):
    """One escaped source for both the offline outline and the interactive map."""
    children = {}
    titles = {n["id"]: n["title"] for n in nodes}
    for node in nodes:
        children.setdefault(node["parent"], []).append(node)
    if not nodes:
        return "<p>Add a knowledge node to begin.</p>"
    lines = []
    stack = list(reversed(children[None]))
    while stack:
        node = stack.pop()
        if node is None:
            lines.append("</ul></li>")
            continue
        key = node["id"]
        status = html.escape(node["status"])
        kind = html.escape(node["kind"])
        label = html.escape(node["title"])
        tag = f'<span class="tag {status}">{status.replace("_", " ")}</span>'
        if key in due:
            tag += ' <span class="tag due">review due</span>'
        lines.append(f'<li><div class="label"><span class="{kind}">{label}</span> {tag}</div>')
        info = [kind, f'{node["est_hours"]:g} h']
        if node["depends_on"]:
            info.append("Requires " + ", ".join(html.escape(titles[k]) for k in node["depends_on"]))
        if node["next_review_date"]:
            info.append("Review " + html.escape(node["next_review_date"]))
        lines.append('<div class="meta">' + " · ".join(info) + "</div>")
        if node["notes"]:
            lines.append("<p>" + html.escape(node["notes"]) + "</p>")
        if key in children:
            lines.append("<ul>")
            stack.append(None)
            stack.extend(reversed(children[key]))
        else:
            lines.append("</li>")
    return "<ul>\n" + "\n".join(lines) + "\n</ul>"


def render_tree(folder, state, report):
    nodes = state["nodes"]
    due = {n["id"] for n in due_reviews(state, parse_date(report["as_of"]))}
    done = sum(n["status"] == "mastered" for n in nodes)
    percent = round(100 * done / len(nodes), 1) if nodes else 0
    progress = f"{percent:g}%"
    page = PAGE.substitute(
        goal=html.escape(state["goal"]), deadline=html.escape(state["deadline"]),
        as_of=html.escape(report["as_of"]), verdict=html.escape(report["verdict"]),
        total=len(nodes), done=done, progress=progress, percent=percent, due=len(due),
        outline=make_outline(nodes, due),
    )
    md = roadmap(state, report, progress, due)
    check_path(folder / "roadmap.md")
    check_path(folder / "knowledge-tree.html")
    atomic_write(folder / "roadmap.md", md)
    atomic_write(folder / "knowledge-tree.html", page)
    return {"rendered": ["roadmap.md", "knowledge-tree.html"], "progress": progress,
            "due_reviews": len(due), "verdict": report["verdict"]}


# The map uses pre-escaped HTML labels directly. Never parse user strings as
# Markdown or interpolate them into JavaScript. The outline also works without JS.
PAGE = Template("""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<link rel="icon" href="data:,">
<title>$goal · JIT Research Coach</title>
<style>
*{box-sizing:border-box}
:root{color:#172d42;background:#f6f8fb;font:15px/1.5 system-ui,"Microsoft YaHei",sans-serif;
  --muted:#56687b;--line:#dce3eb;--blue:#2753b7;--green:#08715c}
body{margin:0;display:flex;flex-direction:column;min-height:100vh;min-height:100dvh}
header,footer{background:white;padding:18px 4vw;border-bottom:1px solid var(--line)}
.row,nav,footer,.brand{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
.row,footer{justify-content:space-between}
.brand{gap:9px;color:var(--blue);font-size:12px;font-weight:750;letter-spacing:.12em}
h1{font-size:clamp(20px,2vw,30px);line-height:1.2;margin:10px 0;letter-spacing:-.025em}
h1,.label,p,.meta{overflow-wrap:anywhere}
.project{flex:1 1 320px}
.meta,footer{color:var(--muted);font-size:13px}
.score{font-variant-numeric:tabular-nums;min-width:200px}
.score strong{font-size:23px}
progress{width:100%;display:block;height:9px;accent-color:var(--green);margin-top:5px}
.tag,.badge{font:bold 11px/1.5 system-ui;padding:3px 7px;border-radius:6px;white-space:nowrap;
  background:#e8edf4;color:#47576c;vertical-align:middle}
.badge{padding:6px 10px;letter-spacing:.05em}
.mastered,.FEASIBLE{color:var(--green);background:#d2f5e9}
.in_progress{color:#194ebe;background:#dbeaff}
.todo{background:#fff;color:var(--muted);box-shadow:inset 0 0 0 1px #cbd5e1}
.due,.TIGHT_NEEDS_SCOPE_CUT{color:#874207;background:#ffebc2}
.HIGH_RISK{background:#ffe1df;color:#952824}
nav{justify-content:space-between;padding-top:14px;margin-top:16px;border-top:1px solid var(--line)}
.legend{font-size:13px;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.foundation:before,.blackbox:before{content:"";display:inline-block;vertical-align:1px;
  width:9px;height:9px;background:#3667d7;border-radius:50%;margin-right:7px}
.blackbox:before{background:#8960bd;border-radius:2px;transform:rotate(45deg)}
button{font:600 13px system-ui;min-height:36px;min-width:38px;padding:6px 11px;
  background:white;color:#294366;border:1px solid #ccd8e6;border-radius:7px;cursor:pointer}
button:hover,button:focus-visible{background:#e9efff;color:#194ebe}
main{position:relative;flex:1;background:radial-gradient(#dbe2ec .8px,transparent 1px) 0 0/20px 20px}
#outline{width:min(94%,940px);margin:24px auto 32px}
ul{padding:0;list-style:none}
li{margin:12px 0}
#outline>ul>li{padding:20px 24px;border-radius:14px;background:#fff;border:1px solid var(--line)}
li ul{margin-left:4px;border-left:2px solid var(--line);padding-left:20px}
li p{font-size:14px;margin:4px 0 0;color:#344f67}
.label{font-size:15px;font-weight:600;line-height:1.8}
.label .tag{margin-left:4px}
#map{position:absolute;inset:0;visibility:hidden}
#map svg{width:100%;height:100%;display:block}
#map .root{font-size:19px;font-weight:750;color:#152f54;line-height:1.3}
body.interactive #map{visibility:visible}
body.interactive main{min-height:420px}
body.interactive #outline{display:none}
footer{border-top:1px solid var(--line);border-bottom:0;padding-block:12px}
@media(max-width:600px){
  header{padding:12px 4vw}.row,nav,.legend{gap:8px}.score{min-width:140px;flex:1}
  .score strong{font-size:18px}.badge{font-size:10px}
  #outline>ul>li{padding:14px}li ul{padding-left:10px}
}
</style>
</head>
<body>
<header>
<div class="row">
  <div class="project">
    <div class="brand">
      <svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true">
        <rect width="26" height="26" rx="7" fill="currentColor"/>
        <path d="M7 7v8q0 4 4 4h7M7 13h5q3 0 3-3V7" fill="none" stroke="white" stroke-width="2"/>
        <circle cx="7" cy="7" r="2" fill="#fff"/><circle cx="15" cy="7" r="2" fill="#92ffe1"/>
        <circle cx="18" cy="19" r="2" fill="#fff"/>
      </svg> JIT RESEARCH COACH
    </div>
    <h1>$goal</h1>
    <div class="meta">Snapshot $as_of &nbsp; / &nbsp; Deadline $deadline</div>
  </div>
  <div class="score"><strong>$progress</strong> &nbsp; <span class="meta">$done of $total mastered</span>
    <progress aria-label="Completion" max="100" value="$percent">$progress</progress>
  </div>
  <span class="badge $verdict">$verdict</span>
</div>
<nav aria-label="Knowledge tree">
  <div class="legend">
    <span class="foundation">Foundation</span><span class="blackbox">Black box</span>
    <span class="tag mastered">mastered</span><span class="tag in_progress">in progress</span>
    <span class="tag todo">todo</span><span class="tag locked">locked</span>
    <span class="tag due">$due due for review</span>
  </div>
  <button id="toggle" hidden>Show outline</button>
</nav>
</header>
<main>
  <section id="outline" aria-label="Knowledge outline">$outline</section>
  <div id="map" class="markmap"><svg aria-label="Interactive knowledge tree"></svg></div>
</main>
<footer>
  <span id="hint" role="status">Outline available offline. The interactive map needs a connection.</span>
  <div id="tools" hidden>
    <button id="fold">Collapse</button>
    <button id="fit">Fit</button>
    <button id="minus" aria-label="Zoom out">−</button>
    <button id="plus" aria-label="Zoom in">+</button>
  </div>
</footer>
<script>
window.markmap = {autoLoader: {
  manual: true, provider: 'jsdelivr',
  baseJs: ['d3@7.9.0/dist/d3.min.js', 'markmap-view@0.18.13/dist/browser/index.js'],
  baseCss: []
}};
</script>
<script src="https://cdn.jsdelivr.net/npm/markmap-autoloader@0.18.13/dist/index.js"></script>
<script>
const byId = id => document.getElementById(id);
async function start() {
  if (!markmap.autoLoader.ready || !byId('outline').querySelector('li')) return;
  await markmap.autoLoader.ready;
  const tree = {content: '<div class="root">' + document.querySelector('h1').innerHTML + '</div>', children: []};
  const items = new Map();
  for (const li of byId('outline').querySelectorAll('li')) {
    const item = {content: li.firstElementChild.outerHTML, children: []};
    const parent = items.get(li.parentElement.closest('li')) || tree;
    parent.children.push(item);
    items.set(li, item);
  }
  const map = markmap.Markmap.create(document.querySelector('#map svg'), {
    maxWidth: 310, spacingVertical: 26, spacingHorizontal: 70, paddingX: 12,
    color: node => ['#2458bc','#098577','#7252ac','#bc6542'][node.state.path.split('.')[1] % 4 || 0],
    duration: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 220
  });
  const toggle = byId('toggle');
  const fold = byId('fold');
  const show = enabled => {
    document.body.classList.toggle('interactive', enabled);
    toggle.textContent = enabled ? 'Show outline' : 'Show map';
    byId('tools').hidden = !enabled;
    byId('hint').textContent = enabled ? 'Drag to pan · Scroll to zoom · Click a circle to fold a branch'
      : 'Outline · Prerequisites and notes';
  };
  // Markmap mutates the input and preserves folded flags across setData calls.
  const reset = level => map.setData(structuredClone(tree), {initialExpandLevel: level});
  await reset(-1);
  show(true);
  await map.fit();
  toggle.hidden = false;
  toggle.onclick = () => {
    show(!document.body.classList.contains('interactive'));
    map.fit();
  };
  byId('fit').onclick = () => map.fit();
  byId('plus').onclick = () => map.rescale(1.25);
  byId('minus').onclick = () => map.rescale(0.8);
  fold.onclick = async () => {
    const collapse = fold.textContent === 'Collapse';
    const level = tree.children.some(node => node.children.length) ? 2 : 1;
    await reset(collapse ? level : -1);
    fold.textContent = collapse ? 'Expand' : 'Collapse';
    await map.fit();
  };
  window.addEventListener('resize', () => map.fit());
}
start().catch(() => {
  document.body.classList.remove('interactive');
  byId('toggle').hidden = byId('tools').hidden = true;
  byId('hint').textContent = 'Map unavailable · Showing the offline outline';
});
</script>
</body>
</html>
""")


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for name, summary in (
        ("init", "Create a project without overwriting existing work"),
        ("replan", "Change scope or capacity without losing history"),
        ("audit", "Compare unfinished work to effective capacity"),
        ("upsert-node", "Add a node or update it by ID"),
        ("due-reviews", "List due reviews, oldest first"),
        ("record-review", "Log one recall attempt"),
        ("render-tree", "Write the Markdown roadmap and HTML mindmap"),
        ("validate", "Check state, references and cycles"),
    ):
        sub = commands.add_parser(name, help=summary, description=summary)
        sub.add_argument("--workspace", required=True, help="project directory")
        if name != "validate":
            sub.add_argument("--as-of", metavar="YYYY-MM-DD", help="default: local date")
        if name in ("init", "replan"):
            sub.add_argument("--goal", required=name == "init")
            sub.add_argument("--deadline", required=name == "init", metavar="YYYY-MM-DD")
            sub.add_argument("--weekly-hours", required=name == "init", type=float)
            sub.add_argument("--buffer-ratio", type=float, help="0.30 to 0.40 (initially 0.35)")
        elif name == "upsert-node":
            sub.add_argument("--id", required=True, help=ID.pattern)
            sub.add_argument("--title", required=True)
            sub.add_argument("--kind", choices=KINDS, required=True)
            sub.add_argument("--est-hours", required=True, type=float, help="remaining focused hours")
            sub.add_argument("--parent", help="grouping ID, empty string clears")
            sub.add_argument("--depends-on", help="comma-separated IDs, empty string clears")
            sub.add_argument("--status", choices=STATUSES)
            sub.add_argument("--resources-json", help="JSON array of resource leads")
            sub.add_argument("--quiz-json", help="JSON array of recall prompts")
            sub.add_argument("--notes", help="dated evidence, blockers and next action")
        elif name == "record-review":
            sub.add_argument("--node-id", required=True)
            sub.add_argument("--result", required=True, choices=("pass", "fail"))
    return cli


def run(args):
    folder = coach_dir(args.workspace)
    path = folder / STATE_FILE
    action = args.command
    requested = getattr(args, "as_of", None)
    as_of = date.today() if requested is None else parse_date(requested, "--as-of")
    if action == "init":
        require(not path.exists(), "State already exists. Use replan to update the project")
        state = {"schema_version": 1, "created_on": as_of.isoformat(),
                 "buffer_ratio": 0.35, "nodes": []}
    else:
        require(path.is_file(), f"No {STATE_FILE} here. Check --workspace or run init first")
        state = json.loads(path.read_text(encoding="utf-8"))
        validate(state)

    if action == "validate":
        return {"valid": True, "nodes": len(state["nodes"])}
    if action == "audit":
        return audit(state, as_of)
    if action == "due-reviews":
        return due_reviews(state, as_of)
    if action == "render-tree":
        return render_tree(folder, state, audit(state, as_of))

    if action in ("init", "replan"):
        changes = {key: getattr(args, key) for key in ("goal", "deadline", "weekly_hours", "buffer_ratio")
                   if getattr(args, key) is not None}
        require(changes, "Specify a new goal, deadline, weekly hours or buffer ratio")
        state.update(changes)
        output = state
    elif action == "upsert-node":
        output = upsert_node(state, args, as_of)
    else:
        output = record_review(state, args.node_id, args.result, as_of)

    state["feasibility"] = audit(state, as_of)
    validate(state)
    folder.mkdir(parents=True, exist_ok=True)
    atomic_write(path, json.dumps(state, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    return output


def main():
    args = parser().parse_args()
    try:
        output = run(args)
        sys.stdout.buffer.write((json.dumps(output, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8"))
    except (ValueError, OSError, OverflowError, RuntimeError) as exc:
        print(f"learning_ops: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
