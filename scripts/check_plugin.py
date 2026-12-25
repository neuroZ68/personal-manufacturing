#!/usr/bin/env python3
"""Check that the plugin is well formed. Standard library only.

- SKILL.md front matter: the name, and a description of at most 1024 characters
  (the limit claude.ai and several agents enforce).
- The version agrees across every manifest and the top CHANGELOG entry.
- Every reference file is reachable from SKILL.md, and every relative link in
  the skill, the README and docs/ points at a file that exists.
- Knowledge hygiene: every scaffold says when to drop it (see
  skills/personal-manufacturing/references/written-for-the-next-model.md).
- House style in prose: no em or en dashes, "compared with".
- Nothing personal: no email addresses, home-folder paths, private share links or long tokens.
- Every bundled script compiles.
"""

import json
import py_compile
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "personal-manufacturing"
errors = []


def rel(p):
    return p.relative_to(ROOT).as_posix()


# 1. front matter
text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
m = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
if not m:
    errors.append("SKILL.md: no front matter")
else:
    fm = dict(re.findall(r"^(name|description):\s*(.*)$", m.group(1), re.M))
    if fm.get("name") != "personal-manufacturing":
        errors.append("SKILL.md: name must be 'personal-manufacturing'")
    d = fm.get("description", "")
    if not d:
        errors.append("SKILL.md: missing description")
    elif len(d) > 1024:
        errors.append(f"SKILL.md: description is {len(d)} characters (max 1024)")
    else:
        print(f"SKILL.md description: {len(d)}/1024 characters")
    body_lines = text[m.end():].count("\n")
    print(f"SKILL.md body: {body_lines} lines")
    if body_lines > 500:
        errors.append(f"SKILL.md: body is {body_lines} lines (keep it under 500; move detail to references/)")

# 2. versions
version = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
v = json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8")).get("version")
if v != version:
    errors.append(f".codex-plugin/plugin.json: version {v} differs from {version}")
for p in json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8")).get("plugins", []):
    if p.get("version") != version:
        errors.append(f"marketplace.json: {p.get('name')} version {p.get('version')} differs from {version}")
top = re.search(r"^## (\d+\.\d+\.\d+)", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
if not top or top.group(1) != version:
    errors.append(f"CHANGELOG.md: top entry {top.group(1) if top else None} differs from {version}")
print(f"version: {version}")

# 3. links
docs = [SKILL / "SKILL.md", ROOT / "README.md", ROOT / "CONTRIBUTING.md"]
docs += sorted((SKILL / "references").glob("*.md")) + sorted((ROOT / "docs").glob("*.md"))
docs += sorted((ROOT / "examples").rglob("*.md")) + sorted((SKILL / "assets").glob("*.md"))
linked_from_skill = set()
for doc in docs:
    if not doc.exists():
        errors.append(f"missing file: {rel(doc)}")
        continue
    src = doc.read_text(encoding="utf-8")
    src = re.sub(r"```.*?```", "", src, flags=re.S)           # links inside code fences are examples
    targets = re.findall(r"\]\(([^)\s]+)\)", src) + re.findall(r'(?:src|href)="([^"]+)"', src)
    for t in targets:
        if re.match(r"[a-z]+:", t) or t.startswith("#"):
            continue
        path = (doc.parent / t.split("#")[0]).resolve()
        if not path.exists():
            errors.append(f"{rel(doc)}: broken link {t}")
        elif doc.name == "SKILL.md":
            linked_from_skill.add(path)
for ref in sorted((SKILL / "references").glob("*.md")):
    if ref.resolve() not in linked_from_skill:
        errors.append(f"{rel(ref)}: not linked from SKILL.md, so no agent will find it")
print(f"links: {len(docs)} documents checked")

# 4. knowledge hygiene
scaffolds = 0
for doc in [SKILL / "SKILL.md"] + sorted((SKILL / "references").glob("*.md")):
    for n, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), 1):
        if re.match(r"\s*(?:[-*]\s+|>\s*)?\*\*Scaffold", line):
            scaffolds += 1
            if "drop when" not in line.lower():
                errors.append(f"{rel(doc)}:{n}: a scaffold must say when to drop it ('Drop when ...')")
print(f"scaffolds: {scaffolds}, each with a drop-when")

# 4a. nothing in the text sets a limit on the agent that reads it: the next one may be able to
UNABLE = re.compile(
    r"(?<!what an )(?<!what the )(?<!what )\b(?:agents?|language models?|AIs?|LLMs?)\s+(?:still\s+|simply\s+)?"
    r"(?:cannot|can ?not|can't|could never|will never|(?:is|are) (?:unable|not able|incapable)|(?:is|are) not (?:yet )?capable)\b"
    r"|\b(?:cannot|can't|can not) (?:yet )?be trusted with\b"
    r"|\bagents? can (?:honestly|realistically|only)\b"
    r"|\bbeyond (?:any|an|the|current|today's) (?:agents?|language models?)\b", re.I)
for text, caught in (
        ("The agent cannot see the printer.", True),
        ("Rules, and what an agent cannot be trusted with yet", True),
        ("What an agent can honestly deliver is a small run.", True),
        ("Routing is beyond today's agents.", True),
        ("A sentence that says what an agent cannot do is out of date.", False),
        ("If you cannot see the bed, ask what is on it.", False),
        ("The turbulence model cannot be right on both sides.", False)):
    assert bool(UNABLE.search(text)) == caught, text
reader_docs = [SKILL / "SKILL.md", ROOT / "README.md"] + sorted((SKILL / "references").glob("*.md"))
reader_docs += sorted((SKILL / "assets").glob("*.md")) + sorted((SKILL / "scripts").glob("*.py"))
for doc in reader_docs:
    for n, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), 1):
        hit = UNABLE.search(line)
        if hit and not re.search(r'"[^"]*' + re.escape(hit.group(0)) + r'[^"]*"', line):      # a quoted example is fine
            errors.append(f"{rel(doc)}:{n}: says what an agent is unable to do ({hit.group(0)!r}); write the condition, "
                          "the proof or a dated note instead (CONTRIBUTING.md)")
print(f"limits: {len(reader_docs)} files set none on the reader")

# 4b. house style in prose: no em or en dashes, "compared with"
style = 0
for doc in docs + [ROOT / "CHANGELOG.md"]:
    if not doc.exists():
        continue
    src = re.sub(r"```.*?```", lambda m: "\n" * m.group(0).count("\n"), doc.read_text(encoding="utf-8"), flags=re.S)
    for n, line in enumerate(src.splitlines(), 1):
        if re.search("[\u2014\u2013]", line):
            errors.append(f"{rel(doc)}:{n}: em or en dash in prose (use a comma, a colon or a new sentence)")
        if re.search(r"\bcompared to\b", line, re.I):
            errors.append(f"{rel(doc)}:{n}: write 'compared with'")
    style += 1
print(f"style: {style} documents free of dashes in prose")

# 5. nothing personal
PRIVATE = [
    (r"[A-Za-z0-9._%+-]+@(?!users\.noreply\.github\.com|example\.(?:com|org))[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "an email address"),
    (r"/Users/(?!you/|me/)[A-Za-z0-9._-]+/", "a home-folder path"),
    (r"claude\.ai/(?:artifact|share|chat)/", "a private share link"),
    (r"\b(?:sk|ghp|gho|xox[abp])[-_][A-Za-z0-9_-]{20,}", "a token"),
]
SKIP_DIRS = {".git", "__pycache__", "results", "node_modules", ".venv"}
for path in ROOT.rglob("*"):
    if not path.is_file() or SKIP_DIRS & set(path.relative_to(ROOT).parts):
        continue
    if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".3mf", ".stl", ".ico"}:
        continue
    try:
        src = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        continue
    if path == Path(__file__).resolve():
        continue
    for pattern, what in PRIVATE:
        hit = re.search(pattern, src)
        if hit:
            line = src.count("\n", 0, hit.start()) + 1
            errors.append(f"{rel(path)}:{line}: looks like {what}")
print("privacy: no email addresses, home paths, share links or tokens")

# 6. scripts compile
count = 0
for script in sorted((SKILL / "scripts").glob("*.py")) + sorted((ROOT / "scripts").glob("*.py")):
    try:
        py_compile.compile(str(script), doraise=True)
        count += 1
    except py_compile.PyCompileError as e:
        errors.append(f"{rel(script)}: {e.msg.strip().splitlines()[-1]}")
print(f"scripts: {count} compile")

for e in errors:
    print("error: " + e, file=sys.stderr)
sys.exit(1 if errors else 0)
