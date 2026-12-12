# Commands and options

The slash commands are thin entry points into this skill. Each command loads `SKILL.md` and then follows its section here. Without a command (plain request or `/bds-cook`) the mode choice from SKILL.md applies.

If the call lacks the required input (script, description), ask for it with a question card (SKILL.md, section "Asking the user: the question card") whose body shows an example of what the input can look like. Every question in every command uses that card.

## Options

The user can write them after any command, in any order and spelling (case, with or without hyphen). German equivalents are accepted too. Unknown words belong to the task, not to the options.

| Option | German | Effect |
|---|---|---|
| `short` | `kurz` | Limit the interview to one round with the most important open questions; decide the rest with your recommendations and list them as assumptions (in `SPECS.md` as `A<n>`) |
| `thorough` | `gründlich` | Work through the whole decision tree from `interview.md` until the frontier is empty; play through edge cases |
| `no-comments` | `ohne Kommentare` | Do not generate `Comment` actions (default: standard header + section comments). Implies `no-standards` for header and sections; the other standard rules still apply |
| `file-only` | `nur Datei` | Deliver only the `.bds` file; still name assumptions and fields the user must fill in, in one sentence (no hand-over sheet) |
| `no-standards` | `ohne Standards` | No header, no sections: only the rules of SKILL.md (the hand-over sheet of SKILL.md section 9 stays). Pass `--no-standards` to `bds_tool.py new`, `build` and `check` |
| `2620` / `2420` | | Format version of the script to write (default: `schema` from the user file, else 2420). Pass `--schema` to `new` or `build`; see `/bds-cook-migrate` |

Without an option: interview depth by script size (small scripts brief, large ones thorough).

---

## /bds-cook-new
New script with interview. Workflow "Create" from SKILL.md, steps 1–7: question cards, `SPECS.md` confirmed by the user, `SPECS.md` re-read, then plan, build, coverage, hand-over. Default depth as above; honour `short`/`thorough`. Standards (`standards.md`) applies unless switched off; check `recipes.md` for a recipe that fits before composing the flow yourself.

## /bds-cook-quick
New script without interview.
1. Derive everything from the user's description; decide every open branch of the decision tree in `interview.md` with your own recommendation. Use a recipe (`recipes.md`) if one fits. Values only the user can know (silent parameters, product code, exact display name) are never guessed: leave their placeholder and ask for exactly these in one message of question cards.
2. Write `SPECS.md` from the request alone (`project-docs.md`, status "assumptions only", every open point as `A<n>`). No confirmation card: re-read it completely and write the script from it, then self-check, fill in its coverage and run `bds_tool.py specs … --script …` (0 errors).
3. Deliver with the hand-over sheet (SKILL.md section 9); its section 10 is the list "Assumptions I made" (one line each, the `A<n>` of `SPECS.md`), so the user can correct specific points. Record the decisions in the project docs as "(unverified, /bds-cook-quick)".
Only if the description is so thin that even the purpose is unclear, ask one single question card.

## /bds-cook-review
Workflow "Review" from SKILL.md with `review-checklist.md`. Without a file: ask for an upload or pasted XML. Several files: each one separately, then an overall summary. Change nothing in the script; at the end offer to fix the findings with `/bds-cook-modify`.

## /bds-cook-modify
Workflow "Modify" from SKILL.md. The requested change is in the call or is asked for. If the script has errors outside the change, report them only, do not fix them unasked.

## /bds-cook-harden
Make an existing script robust according to the standard rules, without changing what it is for.
1. `bds_tool.py plan File.bds Work.bdsplan`, `bds_tool.py check File.bds`, `bds_tool.py summary File.bds`. Read `standards.md` and `review-checklist.md`.
2. List what you will change, grouped, and get a short confirmation with one question card (skip it with `short`):
   - every **Error** and **Risk** of the check (missing 3010, secrets with logging on, `@Var@`, hidden execution off, wrong service or process options …),
   - steps that can fail without a readable result → `ignore_error: 1` + check + `EndBDS` with a message,
   - literals used more than once or likely to change → SETUP parameters,
   - missing idempotency → a CHECK that ends early with success,
   - no proof of the result → VERIFY,
   - no final `EndBDS` → fallback in EXIT; empty or vague `RETURNMESSAGE` → a clear one,
   - x64 mode left on → on/off around the actions that need it,
   - installed software looked up in one list only (32 or 64 bit) → look in both (`variables.md`, subroutine `FindApp` of the recipes),
   - embedded PowerShell without `trap`, with `"{Var}"` for uncontrolled values, or with undocumented exit codes → fixed per `standards.md`,
   - embedded steps a building block can do (`check` notes them, SKILL.md rule 12) → listed as a proposal to make native (it changes the steps, so not done unasked); embedded scripts without a `Why embedded:` line → the line added,
   - header and section comments: add the header with `bds_tool.py new` (copy its header lines to the top of the work plan) if the script has none; an existing own header stays, only the sections are added.
3. Do not change: the order of the working steps, paths, parameters and options that are not wrong, texts shown to end users (unless they are faulty). Anything that would change behaviour beyond "fails clearly instead of silently" is listed as a proposal, not done.
4. `build`, then `diff File.bds New.bds`. Deliver the new file with the hand-over sheet (SKILL.md section 9, the `diff` list in words as its section 2), then the proposals you did not apply.
With standards off (`no-standards`): only the points that are not about header and sections.

## /bds-cook-convert
Turn a batch file or a PowerShell script into a native bDS script. Follow `convert.md` (procedure, mapping tables, what stays embedded). Input: the script as file or pasted text; without it, ask for it. The result is built like a new script (standards, recipe if it is an installation; after the questions `SPECS.md`, re-read, then plan) and delivered with the hand-over sheet (SKILL.md section 9), followed by the table "source line → action", the list of embedded rests with reasons, and the behaviour that differs from the source. `short`: one round of questions at most, the rest as assumptions.

## /bds-cook-migrate
Switch a script between the format versions 2420 (baramundi 24R2 to 2026 R1) and 2620 (2026 R2).
1. `python scripts/bds_tool.py migrate Old.bds New.bds --schema 2620` (or `2420`). Only the version number in the first line of the script changes; every action stays byte-identical, and the result goes through the checker.
2. Tell the user what happened: the two formats differ only in the version number, the actions are the same. The skill's own Studio tests ran on 2026 R1; if the target Studio changes anything while saving the migrated file, a copy of that file is welcome (`/bds-cook-learn`).
3. Going down to 2420: a function that only 2026 R2 has cannot be recognised by the tool. Ask whether the script was edited in 2026 R2 with new building blocks; if so, test it in the older Studio.
4. A script older than 2420 (missing „Unsichtbar ausführen“): the tool refuses. Open and save it in the Studio, which upgrades it; then review it with `/bds-cook-review`.
Several files: one call per file, then a list of the results. New scripts need no migration: write them in the target version directly (option `2620`, or `schema = 2620` in the user file).

## /bds-cook-explain
Explain a script in words without changing it.
1. Purpose in two or three sentences.
2. Flow as a numbered list in Studio terms ("Set variable: …", "Condition: if … then …"), indented like the script. Take numbers, order and indentation from `python scripts/bds_tool.py explain File.bds` and put its lines into words; do not paste the raw output.
3. Inputs (external variables, Install.ini, `{DIP}`), outputs (return values, job message, files, registry), prerequisites (rights, 64-bit, network).
4. Anomalies only briefly at the end ("check in detail with /bds-cook-review"). `python scripts/bds_tool.py summary File.bds` lists parameters, inputs and exits for point 3.
Audience: a colleague who knows baramundi but not this script. Written in the user's language. On request as a Markdown file.

## /bds-cook-testplan
Test instructions for Automation Studio for a script (existing or just created).
1. Preparation: test machine, required files under `{DIP}`, project variables for the debug run.
2. Test cases as a table: case · preparation · expected result (job message, return value, state on the client). At least the success case, every error branch, every condition branch, the "already done" case.
3. Debug hints: where breakpoints make sense (F9), which variables to watch in the variables window, F5 to run.
4. Every value marked **assumption** in the script as its own check item ("look in the dialog whether … is ticked").
5. Optional (offer it): generate a small test script that makes open assumptions visible (one action per question, like a short Studio test script).

## /bds-cook-docs
Output glossary, decisions and `SPECS.md` according to `project-docs.md`. In Claude Code create or update the files under `bds-docs/` and give the path. In claude.ai output them as Markdown files. If there is nothing documented yet, derive a draft from the conversation or a supplied script and mark it as a draft.

## /bds-cook-lookup
Look something up without a script.
1. Find the matching building block in the section files.
2. Answer: which building block (Studio name + `type`), which fields (`python scripts/bds_tool.py fields TYPE` lists them with defaults and option names), a minimal example as plan lines (XML only if the user asks for it), pitfalls (x64, assumptions).
3. If there are several ways (e.g. registry building block vs. PowerShell), recommend the building block (SKILL.md rule 12) and name what only the embedded way could do.
4. If the building block is not in the references: say so and ask for an export.

## /bds-cook-learn
Take a result from a Studio test or export into the references.
1. Read the finding from the call, screenshot or export; for an export compare new elements and values against the reference.
2. Determine the affected file(s) in `references/` and show the change as before/after: **assumption** → **confirmed (test DD.MM.YYYY)**, new values, new building blocks, corrected mistakes. Call out any contradiction with the previous reference explicitly.
3. Add new review rules to `review-checklist.md` and, if they can be checked automatically, propose them for `scripts/bds_tool.py`.
4. In Claude Code change the files directly after confirmation. In claude.ai (skill files are read-only) output the changed files in full so the user can put them into the skill package.
