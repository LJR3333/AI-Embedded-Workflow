"""Check the selected host tools and the portable V1.3 kit; no network or writes."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("profile-audit", "host-regression", "trace-review", "change-brief")


def check_kit(root):
    errors = []
    for suffix in SKILLS:
        name = "embedded-" + suffix
        path = root / ".agents" / "skills" / name / "SKILL.md"
        if not path.is_file():
            errors.append("missing " + name)
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        if (len(lines) < 5 or lines[0] != "---" or lines[3] != "---"
                or lines[1] != "name: " + name
                or not lines[2].startswith("description: ")
                or not lines[2][13:].strip() or not "".join(lines[4:]).strip()):
            errors.append("invalid kit metadata or empty body: " + name)
    for item in ("README.md", "AGENTS.md", "docs/setup.md", "templates/tasks.md",
                 "templates/evidence.md", "templates/profile.md"):
        doc = root / item
        if not doc.is_file():
            errors.append("missing " + item)
            continue
        for url in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
            target = url.split("#")[0]
            if target and not target.startswith("https://") and not (doc.parent / target).exists():
                errors.append(item + " -> " + target)
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", nargs="?", default="all",
                        choices=("all", "stm32", "ota", "nfc"))
    suite = parser.parse_args().suite
    errors = check_kit(ROOT)
    if errors:
        for err in errors:
            print("FAIL", err)
        return 1
    print("PASS kit: four skills, required docs and local links")
    print("Python", sys.version.split()[0])
    missing = []
    if sys.version_info < (3, 10):
        missing.append("Python 3.10+")
    if suite != "nfc":
        compiler = "cl" if os.name == "nt" else "cc"
        if not shutil.which(compiler):
            missing.append(compiler)
        else:
            print("Found", compiler)
    if suite in ("nfc", "all"):
        try:
            v = subprocess.check_output(["node", "--version"], text=True, timeout=10).strip()
            print("Node.js", v)
            if not re.fullmatch(r"v24\.\d+\.\d+", v):
                print("WARN: CI reference version is Node.js 24")
        except (OSError, subprocess.SubprocessError):
            missing.append("Node.js")
    if missing:
        print("BLOCKED", ", ".join(missing))
        return 2
    print("PASS preflight", suite)
    return 0


if __name__ == "__main__":
    sys.exit(main())
