"""
Bulk File Renamer — core logic.
Plans a regex find/replace rename across every file in a folder (non-
recursive), flags any collision before touching disk, and only actually
renames anything when explicitly told to apply the plan — dry-run by
default, same safety pattern as the rest of this project set.
"""

import os
import re


def plan_renames(folder, pattern, replacement, use_regex=True):
    """Returns a list of dicts: {old_name, new_name, status, reason}.
    status is 'unchanged' (skipped), 'ok', or 'collision'. Never touches
    disk — just computes what *would* happen."""
    entries = sorted(
        name for name in os.listdir(folder)
        if os.path.isfile(os.path.join(folder, name))
    )

    planned_new_names = {}
    results = []
    for name in entries:
        if use_regex:
            try:
                new_name = re.sub(pattern, replacement, name)
            except re.error as e:
                results.append({"old_name": name, "new_name": None, "status": "error",
                                 "reason": f"Invalid regex: {e}"})
                continue
        else:
            new_name = name.replace(pattern, replacement)

        if new_name == name:
            results.append({"old_name": name, "new_name": new_name, "status": "unchanged", "reason": None})
            continue

        results.append({"old_name": name, "new_name": new_name, "status": "ok", "reason": None})
        planned_new_names.setdefault(new_name, []).append(name)

    # Second pass: flag collisions — either two files renaming to the same
    # target, or a rename target that already exists on disk and isn't
    # itself being renamed away.
    existing_untouched = set(entries) - {r["old_name"] for r in results if r["status"] == "ok"}
    for result in results:
        if result["status"] != "ok":
            continue
        target = result["new_name"]
        if len(planned_new_names.get(target, [])) > 1:
            result["status"] = "collision"
            result["reason"] = f"Multiple files would be renamed to '{target}'"
        elif target in existing_untouched:
            result["status"] = "collision"
            result["reason"] = f"'{target}' already exists and isn't being renamed"

    return results


def apply_renames(folder, plan):
    """Applies every 'ok' entry in a plan (from plan_renames) via os.rename.
    Returns (renamed_count, errors) — errors is a list of {old_name, reason}."""
    renamed = 0
    errors = []
    for entry in plan:
        if entry["status"] != "ok":
            continue
        old_path = os.path.join(folder, entry["old_name"])
        new_path = os.path.join(folder, entry["new_name"])
        try:
            os.rename(old_path, new_path)
            renamed += 1
        except OSError as e:
            errors.append({"old_name": entry["old_name"], "reason": str(e)})
    return renamed, errors


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Bulk rename files in a folder using regex find/replace.")
    parser.add_argument("folder", help="Folder containing the files to rename")
    parser.add_argument("pattern", help="Regex pattern to find (or plain text with --no-regex)")
    parser.add_argument("replacement", help="Replacement text (supports \\1 backreferences with regex)")
    parser.add_argument("--no-regex", action="store_true", help="Treat pattern/replacement as plain text, not regex")
    parser.add_argument("--apply", action="store_true", help="Actually rename files (default is dry-run preview only)")
    args = parser.parse_args()

    plan = plan_renames(args.folder, args.pattern, args.replacement, use_regex=not args.no_regex)
    changed = [p for p in plan if p["status"] != "unchanged"]

    if not changed:
        print("No files would be renamed — nothing matches the pattern.")
        return

    for entry in changed:
        marker = {"ok": "OK      ", "collision": "COLLISION", "error": "ERROR    "}[entry["status"]]
        line = f"{marker} {entry['old_name']} -> {entry['new_name']}"
        if entry["reason"]:
            line += f"  ({entry['reason']})"
        print(line)

    ok_count = sum(1 for e in changed if e["status"] == "ok")
    print(f"\n{ok_count} file(s) would be renamed, {len(changed) - ok_count} blocked.")

    if args.apply:
        renamed, errors = apply_renames(args.folder, plan)
        print(f"\nRenamed {renamed} file(s).")
        for err in errors:
            print(f"  Failed: {err['old_name']} ({err['reason']})")
    else:
        print("\nDry run — nothing was renamed. Re-run with --apply to actually rename these files.")


if __name__ == "__main__":
    main()
