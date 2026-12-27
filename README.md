# siktir

An agent skill for finishing clear tasks without repeat approvals or duplicate checks.

Place the `siktir` directory containing `SKILL.md` where your skill runner discovers project or user skills. Invoke:

```text
$siktir Convert the attached report to Markdown and keep the original file.
```

| Scenario | Expected behavior |
| --- | --- |
| Clear reversible change | Do it, verify once, deliver. |
| Same action already approved | Do not ask twice. |
| Uncertain external write | Verify whether it landed before retrying. |
| Missing required approval | Pause the affected step and continue independent work. |
