"""Save a mock review read from stdin as a new file reviews/YYYY-MM-DD.md.

Usage: python save_review.py [--root DIR] < review.md
The project root is the nearest directory (from --root or cwd, walking up)
that holds research.config.json. The file is always new: if
reviews/YYYY-MM-DD.md exists, -2, -3, ... is appended. Nothing is ever
overwritten, and nothing outside reviews/ is written. Stdlib only.

/mock-review runs with Edit and Write disallowed, so this script is its only
way to write, and it can only create a new review file.
"""
import datetime
import sys
from pathlib import Path

CONFIG_NAME = "research.config.json"


def main(argv):
    if "--root" in argv:
        i = argv.index("--root")
        if i + 1 >= len(argv):
            print("ERROR --root needs a directory", file=sys.stderr)
            return 2
        start = Path(argv[i + 1])
    else:
        start = Path.cwd()
    start = start.resolve()
    root = next((d for d in [start, *start.parents] if (d / CONFIG_NAME).is_file()), None)
    if root is None:
        print(f"ERROR no {CONFIG_NAME} found in {start} or its parents", file=sys.stderr)
        return 1
    text = sys.stdin.buffer.read().decode("utf-8")
    if not text.strip():
        print("ERROR empty review on stdin; nothing written", file=sys.stderr)
        return 1
    out_dir = root / "reviews"
    out_dir.mkdir(exist_ok=True)
    stem = datetime.date.today().isoformat()
    n = 1
    while True:
        path = out_dir / (f"{stem}.md" if n == 1 else f"{stem}-{n}.md")
        try:
            with open(path, "x", encoding="utf-8", newline="\n") as f:  # "x": fail if it exists
                f.write(text if text.endswith("\n") else text + "\n")
            break
        except FileExistsError:
            n += 1
    sys.stdout.reconfigure(encoding="utf-8")
    print(path.relative_to(root).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
