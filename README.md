# Bulk File Renamer

A local web GUI that renames every file in a folder using a regex
find/replace, with a two-step safety flow: a preview plan is always shown
first, and files are only actually renamed on a separate, explicit
"Apply" click.

![Bulk file renamer previewing a rename plan for three IMG_ files](screenshots/main.png)

## Features

- Regex find/replace across every file in a folder (non-recursive), with
  `\1`-style backreference support — or plain-text replace with the
  "Treat as regex" box unchecked
- Every plan is computed and shown *before* anything is renamed — nothing
  touches disk until "Apply" is clicked separately
- Collision detection: flags (and blocks) any rename that would overwrite
  an existing file or where two files would rename to the same target,
  before you ever hit apply
- Also usable from the CLI directly, with the same dry-run-by-default
  pattern as this project set's other file tools

## Tech Stack

Python 3 · Flask · standard library (`re`, `os`)

## Getting Started

```bash
git clone https://github.com/Kazenubis/bulk-file-renamer.git
cd bulk-file-renamer
pip install -r requirements.txt
python3 app.py
```

Then open `http://127.0.0.1:5000`, enter a folder and a find/replace
pattern, preview the plan, and apply it once it looks right.

From the CLI:

```bash
python3 renamer.py /path/to/folder "^IMG_" "vacation_"          # dry run, preview only
python3 renamer.py /path/to/folder "^IMG_" "vacation_" --apply  # actually renames
```

Run the tests:

```bash
python3 -m unittest test_renamer.py -v
```

## What I Learned

The collision case was easy to get wrong in a subtle way: if two files in
the same folder would both rename to the same target (`a1.txt` and
`a2.txt` both losing their digit and becoming `a.txt`), applying the plan
naively would silently overwrite one with the other. Computing the full
set of planned target names *before* applying anything, and flagging any
target that appears more than once (or already exists on disk) as a
collision rather than an "ok," turns a silent data-loss bug into a plan
the user can see and fix before clicking Apply.
