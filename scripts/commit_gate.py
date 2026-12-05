"""PreToolUse hook: block a `git commit` while the citation checker reports FAIL.

Claude Code runs this before a Bash or PowerShell tool call (see hooks/hooks.json)
and sends the call as JSON on stdin: {"cwd": ..., "tool_input": {"command": ...}}.

Exit 0 lets the call through. Exit 2 blocks it, and stderr is shown to Claude as
the reason. The gate stays out of the way (exit 0) when:
  - the command is not a git commit,
  - no research.config.json is found in cwd or its parents (not a research project),
  - research.config.json sets "commit_gate": false,
  - anything unexpected goes wrong here (a broken gate must not block work).
Stdlib only.
"""
import contextlib
import io
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_citations  # noqa: E402

# "git", then only global options (-c k=v, -C dir, --flag[=v]), then the subcommand "commit".
GIT_COMMIT = re.compile(
    r"(?:^|[\s;&|(])git(?:\.exe)?(?:\s+(?:-[cC]\s+\S+|--?[\w-]+(?:=\S+)?))*\s+commit(?=\s|$)")


def decide(payload):
    """(exit code, message for stderr) for one hook payload."""
    command = (payload.get("tool_input") or {}).get("command") or ""
    if not isinstance(command, str) or not GIT_COMMIT.search(command):
        return 0, ""
    root = check_citations.find_root(Path(payload.get("cwd") or ".").resolve())
    if root is None:
        return 0, ""
    try:
        cfg = json.loads((root / check_citations.CONFIG_NAME).read_text(encoding="utf-8"))
        if isinstance(cfg, dict) and cfg.get("commit_gate") is False:
            return 0, ""
    except (OSError, ValueError):
        pass  # the checker reports a bad config below
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = check_citations.main(["--root", str(root)])
    if code == 0:
        return 0, ""
    fails = [line for line in out.getvalue().splitlines() if line.startswith("FAIL")]
    shown = fails[:20] + ([f"... and {len(fails) - 20} more"] if len(fails) > 20 else [])
    return 2, "\n".join([
        f"Commit blocked: the citation checker reports {len(fails)} FAIL line(s) in {root.as_posix()}.",
        *shown,
        "Fix these (see /check-citations), then commit again. "
        'To turn this gate off for the project, set "commit_gate": false in research.config.json.',
    ])


def main():
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
        code, message = decide(payload if isinstance(payload, dict) else {})
    except Exception as e:  # never block on a gate failure
        print(f"commit gate skipped: {type(e).__name__}: {e}", file=sys.stderr)
        return 0
    if message:
        sys.stderr.reconfigure(encoding="utf-8")
        print(message, file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
