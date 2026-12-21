#!/usr/bin/env python3
"""Lint an Obsidian vault that an agent writes into.

  python vault_lint.py check    VAULT [--strict] [--only RULE] [--report FILE] [--json]
  python vault_lint.py deep     VAULT [same options as check] [--also FILE ...]
  python vault_lint.py kept     --old PATH ... --new PATH ...
  python vault_lint.py unlogged VAULT [--days 14]
  python vault_lint.py snapshot VAULT [--accept-changes]
  python vault_lint.py rules

deep      daily checks plus a maintenance review; reads only
kept      after a cleanup: is every old line still in one of the new files; reads only
check     structure and graph rules; reads only
unlogged  work folders that are newer than their last log line; reads only
snapshot  remember the files in the raw folder (writes VAULT/.vaultlint-raw.json)

Exit codes: 0 clean, 1 findings, 2 input error.
"""
import argparse
import datetime
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import rules                                                   # noqa: E402
from vaultlib import MANIFEST_NAME, InputError, Vault, load_config, walk   # noqa: E402


def build_report(vault, results, limit):
    totals = {level: sum(len(f) for _, lv, _, f in results if lv == level) for level in ("error", "warn", "info")}
    lines = ["VAULT LINT: %d error, %d warn, %d info (%d notes, %d files)"
             % (totals["error"], totals["warn"], totals["info"], len(vault.notes), len(vault.files))]
    for rule_id, level, title, findings in results:
        if not findings:
            continue
        lines += ["", "[%s] %s: %s (%d)" % (level, rule_id, title, len(findings))]
        shown = findings if not limit else findings[:limit]
        lines += ["  " + f for f in shown]
        if len(findings) > len(shown):
            lines.append("  ... %d more (use --max 0 to see all)" % (len(findings) - len(shown)))
    if rules.NOT_CHECKED:
        lines += ["", "NOT CHECKED"] + ["  %s: %s" % item for item in sorted(rules.NOT_CHECKED.items())]
    if vault.unreadable:
        lines += ["", "COULD NOT READ"] + ["  %s" % item for item in vault.unreadable]
    return totals, "\n".join(lines)


def write_report(path, vault, results, summary=""):
    lines = ["---", "type: report", "date: %s" % datetime.date.today().isoformat(), "---", "",
             "# Vault lint report", "", "Read-only run. No note was changed.", "",
             "| Rule | Level | Findings |", "|---|---|---|"]
    if summary:
        lines[7:7] = [summary, ""]
    lines += ["| %s | %s | %d |" % (i, lv, len(f)) for i, lv, _, f in results]
    for rule_id, _, title, findings in results:
        if findings:
            lines += ["", "## %s: %s" % (rule_id, title), ""]
            # findings carry file names in backticks, so the report adds no graph links
            lines += ["- " + f for f in findings]
    if rules.NOT_CHECKED:
        lines += ["", "## Not checked", ""] + ["- %s: %s" % item for item in sorted(rules.NOT_CHECKED.items())]
    if vault.unreadable:
        lines += ["", "## Could not read", ""] + ["- " + n for n in vault.unreadable]
    folder = os.path.dirname(os.path.abspath(path))
    try:
        os.makedirs(folder, exist_ok=True)
        with open(path, "x", encoding="utf-8", newline="\n") as handle:
            handle.write("\n".join(lines) + "\n")
    except OSError as exc:
        raise InputError("choose a new writable report path: %s" % exc)


def cmd_kept(args):
    from maintenance import kept
    result = kept(args.old, args.new)
    if args.json:
        print(json.dumps(result, indent=1))
    else:
        print("KEPT: %(kept)d of %(lines)d lines; old %(old_characters)d characters, "
              "new %(new_characters)d characters" % result)
        for item in result["missing"]:
            print("  missing " + item)
        for item in result["not_compared"]:
            print("  not compared (not .md or .txt) " + item)
    return 1 if result["missing"] or result["not_compared"] else 0


def cmd_check(vault, args):
    if args.command == "deep":
        from maintenance import load_also
        load_also(vault, args.also)
    results = rules.run_rules(vault, args.only, args.command == "deep")
    totals, text = build_report(vault, results, args.max)
    payload = {"totals": totals, "not_checked": rules.NOT_CHECKED,
               "findings": {i: f for i, _, _, f in results if f}}
    summary = ""
    if args.command == "deep":
        from maintenance import context_summary
        payload["context"] = context_summary(vault)
        summary = "Instruction scope: {files} files, {characters} characters".format(**payload["context"])
        largest = "".join("\n- %d characters: %s" % (size, path.replace("`", "").replace("[", "%5B"))
                          for path, size in payload["context"]["largest"])
        summary += "\n" + largest if largest else ""
        text = summary + "\n\n" + text
    if vault.unreadable:
        payload["unreadable"] = vault.unreadable
    if args.json:
        print(json.dumps(payload, indent=1))
    else:
        print(text)
    if args.report:
        write_report(args.report, vault, results, summary)
        if not args.json:
            print("\nReport written: %s" % args.report)
    return 1 if totals["error"] or (args.strict and totals["warn"]) else 0


def unlogged(vault, days):
    """[(folder, newest file day, last logged day or None, newest file)]"""
    log_path = os.path.join(vault.root, vault.config["log"])
    if not os.path.isfile(log_path):
        raise InputError("no log file at %s (set \"log\" in .vaultlint.json)" % vault.config["log"])
    with open(log_path, encoding="utf-8-sig", errors="replace") as handle:
        log_lines = handle.read().splitlines()
    oldest = datetime.date.today() - datetime.timedelta(days=days)
    missing = []
    for work in vault.config["work_dirs"]:
        base = os.path.join(vault.root, work)
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            folder = os.path.join(base, name)
            if not os.path.isdir(folder) or name.startswith(("_", ".")):
                continue
            newest = None
            for relative in walk(folder):
                if relative.lower().endswith((".md", ".txt")):
                    stamp = os.path.getmtime(os.path.join(folder, relative))
                    if newest is None or stamp > newest[0]:
                        newest = (stamp, relative)
            if not newest:
                continue
            day = datetime.date.fromtimestamp(newest[0])
            if day < oldest:
                continue
            wanted = re.compile(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", re.I)
            logged = []
            for line in log_lines:
                match = re.match(r"(?:-\s*)?(\d{4}-\d{2}-\d{2})", line)
                if match and wanted.search(line):
                    logged.append(match.group(1))
            last = max(logged) if logged else None
            if last is None or last < day.isoformat():
                path = "%s/%s" % (work.strip("/"), name)
                missing.append((path, day.isoformat(), last, "%s/%s" % (path, newest[1])))
    return missing


def cmd_unlogged(vault, args):
    if not any(os.path.isdir(os.path.join(vault.root, w)) for w in vault.config["work_dirs"]):
        raise InputError("none of the work folders exists: %s" % ", ".join(vault.config["work_dirs"]))
    missing = unlogged(vault, args.days)
    for folder, day, last, newest in missing:
        print("MISSING  %s | newest file %s | last log %s | %s" % (folder, day, last or "never", newest))
    print("RESULT: %d folder(s) with work that the log does not mention" % len(missing))
    return 1 if missing else 0


def cmd_snapshot(vault, args):
    if not os.path.isdir(os.path.join(vault.root, vault.config["raw_dir"])):
        raise InputError("no raw folder: %s" % vault.config["raw_dir"])
    difference = rules.raw_differences(vault)
    if difference and (difference[0] or difference[1]) and not args.accept_changes:
        for label, names in zip(("deleted", "changed"), difference):
            for name in names:
                print("%s: %s" % (label, name))
        print("Snapshot NOT replaced. Restore these files, or pass --accept-changes if the change is intended.")
        return 1
    files = rules.hash_raw(vault)
    with open(os.path.join(vault.root, MANIFEST_NAME), "w", encoding="utf-8", newline="\n") as handle:
        json.dump({"date": datetime.datetime.now().isoformat(timespec="seconds"), "files": files},
                  handle, ensure_ascii=False, indent=1, sort_keys=True)
    print("Snapshot saved: %d file(s) in %s/ -> %s" % (len(files), vault.config["raw_dir"], MANIFEST_NAME))
    return 0


def main(argv):
    parser = argparse.ArgumentParser(prog="vault_lint.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (("check", "run the structure and graph rules"),
                            ("deep", "daily checks plus a maintenance review"),
                            ("unlogged", "find work that was never logged"),
                            ("snapshot", "remember the raw folder")):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("vault", help="vault folder")
        p.add_argument("--config", help="settings file (default: VAULT/.vaultlint.json)")
        if name in ("check", "deep"):
            p.add_argument("--strict", action="store_true", help="warnings also give exit code 1")
            p.add_argument("--only", action="append", default=[], metavar="RULE", help="run only this rule")
            p.add_argument("--max", type=int, default=20, help="findings shown per rule, 0 = all (default 20)")
            p.add_argument("--report", metavar="FILE", help="also write a Markdown report to FILE")
            p.add_argument("--json", action="store_true", help="print JSON")
        elif name == "unlogged":
            p.add_argument("--days", type=int, default=14, help="look back this many days (default 14)")
        else:
            p.add_argument("--accept-changes", action="store_true",
                           help="replace the snapshot although raw files changed or were deleted")
        if name == "deep":
            p.add_argument("--also", action="append", default=[], metavar="FILE",
                           help="instruction file outside the vault to include (repeatable)")
    p = sub.add_parser("kept", help="check that a cleanup lost no line")
    p.add_argument("--old", nargs="+", required=True, metavar="PATH", help="backup files or folders")
    p.add_argument("--new", nargs="+", required=True, metavar="PATH", help="current files or folders")
    p.add_argument("--json", action="store_true", help="print JSON")
    sub.add_parser("rules", help="list the rules")
    try:
        args = parser.parse_args(argv)
    except SystemExit as stop:
        return 0 if stop.code == 0 else 2
    if args.command == "rules":
        from maintenance import EXTRA
        for rule_id, level, title, _ in rules.RULES + EXTRA:
            if rule_id == EXTRA[0][0]:
                print("Deep only:")
            print("%-20s %-5s %s" % (rule_id, level, title))
        return 0
    try:
        if args.command == "kept":
            return cmd_kept(args)
        config = load_config(args.vault, args.config)
        if args.config and not os.path.exists(args.config):
            raise InputError("settings file not found: %s" % args.config)
        vault = Vault(args.vault, config)
        return {"check": cmd_check, "deep": cmd_check, "unlogged": cmd_unlogged, "snapshot": cmd_snapshot}[args.command](vault, args)
    except InputError as error:
        print("error: %s" % error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
