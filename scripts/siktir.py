"""Local command for the Siktir agent skill."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from uuid import UUID

VERSION = "2.0.0"
MODES = ("auto", "fast", "deep", "safe", "economy", "devops", "silent")
SKILL = Path(__file__).resolve().parents[1] / "SKILL.md"


def parser():
    p = argparse.ArgumentParser(description="Finish a scoped task with Codex in the current directory.",
        epilog='Example: siktir --mode deep "Review the pending changes and run relevant tests"')
    p.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    p.add_argument("-m", "--mode", choices=MODES, action="append", help="Repeat for compatible modes")
    p.add_argument("--lang", choices=("auto", "en", "fa"), help="Response language")
    p.add_argument("--resume", metavar="UUID", help="Continue an explicit Codex session in the same project")
    p.add_argument("--dry-run", action="store_true", help="Print the request locally without running Codex")
    p.add_argument("--doctor", action="store_true", help="Check the skill and Codex executable locally")
    p.add_argument("--verbose", action="store_true", help="Show Codex diagnostics and tool activity")
    p.add_argument("--stats", action="store_true", help="Print session ID and reported token counts on stderr")
    p.add_argument("task", nargs="*", help="Quoted task, or - for standard input")
    return p


def request(args, p):
    modes = args.mode or os.getenv("SIKTIR_MODE", "auto").split(",")
    lang = args.lang or os.getenv("SIKTIR_LANG", "auto")
    if not set(modes) <= set(MODES) or lang not in ("auto", "en", "fa"):
        p.error("Check SIKTIR_MODE and SIKTIR_LANG")
    if "fast" in modes and "deep" in modes:
        p.error("Choose fast or deep")
    if args.resume:
        try:
            args.resume = str(UUID(args.resume))
        except ValueError:
            p.error("Use an explicit session UUID")
    task = " ".join(args.task).strip()
    if task == "-" or (not args.task and not args.resume and not sys.stdin.isatty()):
        task = sys.stdin.read().strip()
    if not task and args.resume:
        task = "Continue the last unfinished task in this session after verifying current state."
    if not task:
        p.error("Provide a task or use --resume UUID")
    locale = {"auto":"Match the user's language", "en":"English", "fa":"Persian"}[lang]
    rules = SKILL.read_text(encoding="utf-8").split("---\n", 2)[-1]
    return (rules + "\nSelected modes: " + ", ".join(dict.fromkeys(modes)) +
            (" + resume" if args.resume else "") + "\nResponse language: " + locale +
            "\nUser task:\n" + task + "\n")


def run(cmd, prompt, stats):
    # Keep tool output off the terminal. Only surface final messages and counters.
    last = session = None
    totals = {}
    failed = False
    completed = False
    with tempfile.TemporaryFile() as stream:
        stream.write(prompt.encode("utf-8"))
        stream.seek(0)
        proc = subprocess.Popen(cmd, stdin=stream, stdout=subprocess.PIPE,
                                text=True, encoding="utf-8", errors="replace")
        try:
            for line in proc.stdout:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(event, dict):
                    continue
                kind = event.get("type")
                if kind == "thread.started":
                    session = event.get("thread_id")
                elif kind == "turn.failed":
                    failed = True
                elif kind == "item.completed":
                    item = event.get("item") or {}
                    if isinstance(item, dict) and item.get("type") == "agent_message" and item.get("text"):
                        last = item["text"]
                elif kind == "turn.completed":
                    completed = True
                    for key, val in (event.get("usage") or {}).items():
                        if key in ("input_tokens","cached_input_tokens","output_tokens") and type(val) is int:
                            totals[key] = totals.get(key, 0) + val
            code = proc.wait()
        except BaseException:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            raise
        finally:
            proc.stdout.close()
    if stats or failed or code or not last or not completed:
        print(json.dumps({"session":session, "usage":totals}), file=sys.stderr)
    if code or failed or not last or not completed:
        print("Siktir could not confirm completion. Inspect existing changes before retrying.", file=sys.stderr)
        return code or 1
    print(last)
    return 0


def main():
    p = parser()
    args = p.parse_args()
    exe = shutil.which("codex")
    if args.doctor:
        print("Skill:", SKILL if SKILL.is_file() else "missing")
        print("Codex:", exe or "missing")
        return 0 if exe and SKILL.is_file() else 1
    if args.verbose and args.stats:
        p.error("Use --stats without --verbose")
    try:
        prompt = request(args, p)
        if args.dry_run:
            print(prompt, end="")
            return 0
        if not exe:
            p.error("Codex CLI is missing. Install and sign in to Codex first.")
        cmd = [exe, "exec"]
        if args.resume:
            cmd += ["resume", args.resume]
        if args.verbose:
            return subprocess.run(cmd + ["-"], input=prompt, encoding="utf-8").returncode
        return run(cmd + ["--json", "-"], prompt, args.stats)
    except OSError as exc:
        p.error(str(exc))
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
