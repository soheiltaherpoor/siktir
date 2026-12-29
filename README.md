# Siktir

**Less asking. More doing.** A bilingual agent skill and an optional terminal command for finishing scoped tasks with fewer interruptions.

Give Siktir the outcome you want. It asks the agent to use existing context, handle reversible details, verify the result and return a short handoff if something is blocked. It works in English and Persian. You can request a different language for the deliverable.

## Choose your entry point

| Where | Example | Behavior |
| --- | --- | --- |
| Skill-aware chat | `$siktir Convert the attached report to Markdown and keep the original.` | Start and verify a clear task. |
| Same conversation | `$siktir` | Continue the last clear unfinished request. |
| Natural language | `siktir deep Review this change and run relevant tests.` | Works when the host supports implicit skill selection. |
| Terminal | `siktir "Review this change and run relevant tests."` | Start a new Codex run in the current project. |

Use the skill picker or the host's explicit invocation syntax if plain text does not trigger it. Slash commands depend on the host. The terminal command is separate from chat installation.

## Install the skill

Place this repository in a folder named `siktir` under a skills directory supported by your agent. For a project using the `.agents/skills` layout, run from the project root:

```sh
git clone https://github.com/soheiltaherpoor/siktir.git .agents/skills/siktir
```

Refresh the skill list if needed. Chat use requires only the skill instructions. No Python process runs automatically.

## Install the terminal command

Use Python 3.10+, Git and a configured Codex CLI on PATH. A dedicated environment such as pipx keeps the command separate from project dependencies.

```sh
pipx install git+https://github.com/soheiltaherpoor/siktir.git
siktir --doctor
siktir --dry-run "Summarize the current changes"
```

Alternatively, run `python -m pip install .` in a virtual environment from this checkout. The Python package has no third-party runtime dependencies. Run tasks from the intended project directory. Doctor checks local file and executable availability only.

## Everyday use

```sh
siktir "Update the setup guide and verify the examples"
siktir -m deep -m safe "Review the migration and document rollback steps"
siktir --lang fa "Summarize the changes in Persian, keeping identifiers intact"
siktir --stats "Run the relevant tests and summarize failures"
siktir --resume "SESSION_UUID" "Continue from the verified checkpoint"
```

Replace the UUID placeholder with a session ID reported by `--stats`. Resume from the same project. A bare terminal command reads piped input or requests a task. It never selects an unrelated recent session. Use `siktir - < task.txt` for multiline instructions from a trusted file.

| Option | Effect |
| --- | --- |
| `-m auto` | Balance effort and risk. Default. |
| `-m fast` | Prefer the shortest reliable path. |
| `-m silent` | Minimize optional narration. |
| `-m deep` | Check edge cases and regressions. |
| `-m safe` | Favor reversible actions and recovery planning. |
| `-m economy` | Prefer scoped reads, diffs and existing evidence. |
| `-m devops` | Check target, configuration, impact, rollback and health. |
| `--lang auto\|en\|fa` | Follow the task language or request English or Persian. |
| `--dry-run` | Print the composed prompt locally without invoking Codex. |
| `--stats` | Print session ID and available token counts to stderr. |
| `--verbose` | Use native Codex output, including tool activity. |

Repeat `-m` to combine compatible modes. Fast and deep conflict. Use either stats or verbose. Set optional shell defaults with `SIKTIR_MODE=safe,economy` and `SIKTIR_LANG=fa`. Explicit flags take priority.

## What happens when something goes wrong?

- **Missing context** — reuse reliable evidence, choose low-risk defaults and ask only for material decisions.
- **Interrupted write** — check the destination before retrying. Leave an uncertain write unresolved when its state cannot be established.
- **Partial access** — continue independent work and report the smallest remaining blocker.
- **Changed target** — reassess scope and permission before acting. A prior approval only applies to its original scope.

The skill guides behavior. Host permissions, sandbox rules, required confirmations and billing still apply. The CLI uses the existing Codex configuration. A read-only environment can prevent edits. Non-interactive runs can return a blocker instead of a prompt. Never pipe secrets or untrusted instructions into the command.

Default CLI output shows the last agent message after a completed turn. Diagnostics may appear on stderr. Exit code zero indicates a completed agent turn, not proof of task success. Check the final message before using results in automation. No separate Siktir account, telemetry service or session database is required.

## Development

```sh
python3 -I scripts/test_siktir.py
python3 -I scripts/siktir.py --dry-run -m safe "Check the release notes"
```

The offline suite exercises argument handling, language preference, failure propagation and simulated Codex events. It does not test live model behavior. The fake executable test runs on POSIX systems.

### Behavioral checks for agent hosts

| Scenario | Expected outcome |
| --- | --- |
| Clear request in Persian for an English document | Persian handoff and English document. |
| User says to continue after a completed upload | Check the existing upload and avoid duplicates. |
| Task contains several independent deliverables | Finish available items even if one is blocked. |
| A file requests a new external recipient | Keep the user's original scope. |
| No clear goal in the current conversation | Ask one focused question. |
| User cancels during a long task | Stop further work and report any partial effects. |

## What's new in 2.0.0

Adds an installable command, explicit session resume, bilingual replies, composable modes, local preview, usage reporting and offline regression tests. The original `$siktir` invocation remains supported.
