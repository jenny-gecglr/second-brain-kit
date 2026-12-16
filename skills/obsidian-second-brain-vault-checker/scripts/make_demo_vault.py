#!/usr/bin/env python3
"""Create a small made-up vault with typical agent mistakes, to try the linter on.

  python make_demo_vault.py FOLDER      FOLDER must not exist yet or be empty
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TODAY = datetime.date.today().isoformat()

PAGE = "---\ntype: %s\n---\n# %s\n\n%s\n"
BEFORE = {
    "AGENTS.md": "# Rules\n\nFiles under raw/ are never edited. Every finished task adds one line to wiki/log.md.\n",
    "raw/interview.txt": "Original transcript. Do not edit.\n",
    "raw/pricing-page.md": "# Pricing page, saved as it was\n\nStarter plan, team plan, company plan.\n",
    "wiki/index.md": "# Index\n\n- [[Garden plan]]\n- [[Watering schedule]]\n",
    "wiki/Garden plan.md": PAGE % (
        "project", "Garden plan",
        "Raised beds along the south wall. Water by the [[Watering schedule]] and check [[Soil test]] "
        "before planting. The colour of the labels is #3a7f2c and the plan lives in [[beds.json]]."),
    "wiki/Watering schedule.md": PAGE % (
        "rule", "Watering schedule",
        "Early morning, three times a week in summer, once a week in spring. See [[Garden plan]]."),
    "wiki/note 3.md": "Loose thought, saved by the agent without frontmatter. It links to nothing at all.\n",
    "wiki/decisions/drip-line.md": "---\ntype: decision\ndate: 2099-01-01\n---\n# Drip line\n\n"
                                   "We chose a drip line over a sprinkler. Context: [[Garden plan]].\n",
    "wiki/seed list.md": "---\ntype: list\n---\n# Seed list\n",
    "wiki/log.md": "# Log\n\n- 2026-01-05 | set up the vault\n",
    "outputs/seed-order/order draft.md": "# Seed order draft\n\nTomato, basil and beans. Not logged anywhere yet, "
                                         "see [[Garden plan]] for the bed sizes.\n",
}


def write(root, relative, text):
    path = os.path.join(root, relative)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def build(root):
    for relative, text in BEFORE.items():
        write(root, relative, text)
    write(root, ".obsidian/graph.json", json.dumps({"colorGroups": [{"query": "path:wiki"}]}))
    done = subprocess.run([sys.executable, "-B", "-X", "utf8", os.path.join(HERE, "vault_lint.py"), "snapshot", root],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise SystemExit("snapshot failed: " + done.stderr)
    # what happens after the snapshot: an agent edits a source file and leaves an empty note
    write(root, "raw/interview.txt", "Original transcript, 'tidied up' by an agent.\n")
    write(root, "Untitled.md", "")


def main():
    parser = argparse.ArgumentParser(description="Create a made-up demo vault.")
    parser.add_argument("folder")
    folder = parser.parse_args().folder
    if os.path.exists(folder) and (not os.path.isdir(folder) or os.listdir(folder)):
        print("error: %s exists and is not an empty folder" % folder, file=sys.stderr)
        return 2
    build(folder)
    print("Demo vault created: %s" % folder)
    return 0


if __name__ == "__main__":
    sys.exit(main())
