"""
Bulk File Renamer — Flask GUI.
Two-step flow: preview a regex find/replace plan first, then a separate
explicit "Apply" action actually renames anything — a plan is never
applied by the same click that generated it.
"""

from pathlib import Path

from flask import Flask, render_template, request

import renamer

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def index():
    folder = request.form.get("folder", "").strip()
    pattern = request.form.get("pattern", "")
    replacement = request.form.get("replacement", "")
    use_regex = request.form.get("use_regex") != "off"
    error = None
    plan = None
    applied_summary = None

    if request.method == "POST":
        path = Path(folder).expanduser()
        if not path.is_dir():
            error = f'"{folder}" is not a folder that exists on this machine.'
        elif not pattern:
            error = "Enter a pattern to find."
        else:
            action = request.form.get("action", "preview")
            plan = renamer.plan_renames(str(path), pattern, replacement, use_regex=use_regex)
            if action == "apply":
                renamed, errors = renamer.apply_renames(str(path), plan)
                applied_summary = {"renamed": renamed, "errors": errors}
                # Re-plan against the now-renamed folder so the table reflects reality.
                plan = renamer.plan_renames(str(path), pattern, replacement, use_regex=use_regex)

    return render_template(
        "index.html", folder=folder, pattern=pattern, replacement=replacement,
        use_regex=use_regex, error=error, plan=plan, applied_summary=applied_summary,
    )


if __name__ == "__main__":
    app.run(debug=True)
