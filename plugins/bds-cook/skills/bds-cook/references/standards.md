# Standards

The standards are how every new script looks and behaves unless the user says otherwise: a fixed header, six sections, parameters in one place, an explicit result at every exit. It makes scripts from different people read the same way and lets a script run as a job without rework.

**On by default.** Off for one request with the option `no-standards` („ohne Standards“), off for good with `standards = off` in the user file. When it is off, apply only SKILL.md rules 3 to 10 and 12 and pass `--no-standards` to `new`, `build` and `check`.

The style is the user's to change: the templates are plain files (see "Templates"), and the rules below are defaults. A decision of the user that deviates from a rule wins; record it in the decisions (`project-docs.md`).

## The user file `bds-user.ini`

Author and company never come from the skill. They come from a small file that belongs to the user:

```
python scripts/bds_tool.py user                 which file is in use, what it says, standards on/off
python scripts/bds_tool.py user --init [PATH] --first-name … --last-name … --company …
```

Search order: environment variable `BDS_USER_FILE`, the folder of the script being written, the current folder, then `<user folder>/.bds-cook/bds-user.ini`. The file also holds the defaults `standards`, `schema` (2420 or 2620), `date_format` and the paths of own templates. A commented sample is `templates/bds-user.sample.ini`.

If no file is found:
1. Ask for first name, last name and company in one question card **without a suggested name**: the `➡️` line names no person and no company, it says what happens without an answer, e.g. `➡️ **Bitte selbst eintragen**: Ohne Antwort setze ich Platzhalter, die du im Studio ersetzt.` Names count only when the user types them in this conversation or they stand in the user file or the project instructions. A name you know from anywhere else (account, memory, earlier conversations, an example script) is not used and not suggested.
2. No answer (the user skips the card or says "rest as recommended"): pass `--first-name "<First Name>" --last-name "<Last Name>" --company "<Company>"` to `new`. These placeholders build, `check` notes them, and the hand-over lists them as "to fill in". Record it in `SPECS.md` (section 9) instead of a decision.
3. Where files persist (Claude Code, a local folder): offer to write the file with `user --init` once the user has given the names. Where they do not persist (claude.ai): pass `--first-name`, `--last-name`, `--company` to `new`, and tell the user that an uploaded `bds-user.ini` or a line in the project instructions saves the question next time.
4. Never invent a name, and never take it from an example script.

## Starting a script

```
python scripts/bds_tool.py new Name.bdsplan --title "7-Zip install" --description "Installs 7-Zip silently." --description "Skips if it is already installed."
```

`new` copies `templates/script.bdsplan`, fills the placeholders and writes the plan. The placeholders are `[[First Name]]`, `[[Last Name]]`, `[[Company]]`, `[[Title]]`, `[[Description]]`, `[[Date]]`, `[[Version]]` (double square brackets, because baramundi itself replaces `{Name}`). `--version` defaults to 1.0, the date to today. Each `--description` is one comment line of the header. Further switches: `--recipe NAME` (see `recipes.md`), `--set "Name=value"` for the values of a recipe, `--schema 2620`, `--template FILE`, `--no-standards`, `--force`.

A placeholder that is still in the script stops `build` with an error. That is intended: fill it, do not delete the line.

## Rules

1. **Header.** The script starts with the header block of the template: author, version, last change, changelog, description. The script properties (name, version, author, comment) carry the same values. ⚙ The fixed words of the template (`Author:`, `Version:`, `Last modified by:`, `Changelog:`, `Description:` and the six section lines with their short explanations) stay exactly as the template has them, whatever language the user speaks; a user who wants them in another language changes the template (see "Templates"). Everything you write yourself into the script is English: description lines, changelog entries, further comments, messages (SKILL.md, "Language").
2. **Sections.** Six comment lines structure the flow, always in this order: `=== SETUP ===` parameters and variables · `=== CHECK ===` preconditions, exit early if there is nothing to do · `=== RUN ===` the actual work · `=== VERIFY ===` confirm the result · `=== CLEANUP ===` remove temporary files, reset modes · `=== EXIT ===` result messages and fallback. A section without actions keeps its comment line. Actions stand at the same level as the section comments, not indented below them. Subroutines follow after the EXIT section.
3. **Parameters, not literals.** Every value that differs per package, version or environment (paths, names, versions, options, limits) is set once in SETUP with `SetVar` and used as `{Name}` everywhere else. Later changes then touch one line. Variable names are the glossary terms. A value that is set per job is taken over there too: `SetVar Name = {JobParam.Name}` (`job-parameters.md`).
4. **Check before acting.** If the target state can already be there (installed, value set, file present), CHECK finds out and ends with success and a message saying so. A second run of the script must not fail or do the work twice.
5. **Explicit errors.** A step that can fail in a way the user should read about gets `ignore_error: 1`, followed by `Conditional {BDScript.LastResult} = FAILED` with an `EndBDS` (mode error) whose message names what failed and the exit code or path needed to find out why.
6. **Verify.** After RUN, VERIFY proves the result with a second look (installed software, file, registry value, service state), not with the exit code alone.
7. **Fallback.** The flow ends with an unconditional `EndBDS` in EXIT. No path runs off the end of the script without a result message. ⚙
8. **Messages.** Every `EndBDS` has a `RETURNMESSAGE` a colleague understands in the job overview without opening the script: what happened, to what, and the decisive value. Written in English, like every text in the script (language rule in `SKILL.md`).
9. **Secrets.** Steps that handle passwords, keys or accounts have logging off (`logging_enabled: 0`); encrypted fields stay empty for the Studio (SKILL.md rule 5). Never write a secret to a log line, a file or a job message. ⚙ (partly)
10. **x64 mode in blocks.** `SetX64Mode on` directly before the actions that need the 64-bit view, `SetX64Mode off` directly after them. Never leave it on for the rest of the script. ⚙
11. **Clean up.** Temporary files and folders the script created are removed in CLEANUP; a keyboard and mouse lock is always released, also on the error path.

⚙ = `bds_tool.py check` and `build` report it (as note, placeholders as error).

## Embedded PowerShell

Embed only what no building block can do (SKILL.md rule 12, mapping tables in `convert.md`). For anything beyond a short probe, start from the PowerShell template:

```
python scripts/bds_tool.py new Step.ps1 --title "…" --description "…" --why "…" --var resultFile=ResultFile --exit "2=not installed"
```

and use the file in the plan with `SCRIPT:< Step.ps1`. The template brings the header box, the settings block (`$ErrorActionPreference = 'Stop'`), a log under `%ProgramData%\baramundi\Logs\<LogFolder>\<LogName>.log` (`--log-folder`, `--log-name`; default: the title), `Write-Log`, and a `trap` that logs and ends with exit code 99. Your code goes into the "Script Area".

Rules for the PowerShell part:
- **Exit codes:** 0 = success · 1 = PowerShell could not run the script (syntax error; never use it yourself) · 2 to 98 = results the script defines · 99 = unhandled error (trap). Every code the script can return is listed in the header (`--exit "N=meaning"`) and in `RETURNCODES` of the action if it counts as success; take the code into a variable with `VARNAME`.
- **Values from bDS** come in at the top, in the region "variables (baramundi)", one line each (`--var psName=BdsVariable`), in single quotes: `$dip = '{DIP}'`. A value the script does not control (user input, free text, names) comes in as a single-quoted here-string, because an apostrophe in the value would break `'…'`:
  ```
  $name = @'
  {UserInput}
  '@
  ```
- **Passwords** always as such a here-string, with logging off for the action, and never through `Write-Log`.
- **Text back to bDS:** the exit code for decisions; for one line of text write a file and read it with `EvalVar` `TextFile` (recipe `powershell-step`).
- **ASCII only** in the PowerShell text. Messages for people belong in bDS actions (`ShowMsg`, `EndBDS`), not in the embedded script.
- **Why embedded:** every embedded script (PowerShell and CMD) names the reason no building block can do the step: `--why "…"` fills the line in the template header; a short probe or a CMD script starts with `# Why embedded: …` (CMD: `REM Why embedded: …`). ⚙
- **Short probes** (a few lines that only read something and answer with an exit code) do not need the template; they still need `trap { exit 99 }`, the `Why embedded` line and a comment line listing their exit codes.
- After editing a header box by hand, `python scripts/bds_tool.py box Step.ps1` straightens its right border. A leftover stub (`$ = '{_}'`, `<LogFolder>`, `<LogName>`) stops `build`.

## Changing a script that follows the standards

When a script with this header is changed (Modify, `/bds-cook-harden`): raise `Version` under "Last modified by", set "Last modified" to today and "Last modified by" to the current user (from the user file), and add one comment line below `Changelog:` at the same indentation as the existing entries, newest last: `<version>: <what changed>`. The first `Version` line under "Author" is the version of the first release and stays. The script property `Version` follows the new version. Never rewrite or reorder older changelog lines.

A script without this header keeps its own style when it is modified; offer `/bds-cook-harden` instead of converting it unasked.

## Templates

| File | Used for |
|---|---|
| `templates/script.bdsplan` | header and sections of a script. The line `#@body` separates header and body; a recipe replaces the body |
| `templates/powershell.ps1` | skeleton of an embedded PowerShell script |
| `templates/bds-user.sample.ini` | sample of the user file |

Own templates: copy a template, change it, and enter its path as `script_template` or `powershell_template` in the user file (or pass `--template FILE`). Keep the placeholders you want filled and, in the script template, the line `#@body`. To design the header in the Studio instead: build the template to a `.bds` (`build Template.bdsplan Template.bds --as-template`), edit it there, and turn it back with `bds_tool.py plan`. `bds_tool.py check File.bds --as-template` checks a template without complaining about its placeholders.

## Hand-over

Every delivered script comes with the hand-over sheet. Its form is fixed in SKILL.md, section 9 (title, 11 sections, `bds_tool.py handover` check). Where the facts come from:

- **Parameters (3):** the SETUP variables of `summary`. Variables `summary` lists as "working variables" are changed by the script itself; they are not for the user to set.
- **Needed from outside (4):** job parameters to create at the application (name, type, required or optional, meaning, example value; `job-parameters.md`), variables the job, the Install.ini or a custom variable must provide, files that must lie under `{DIP}`.
- **Exits (5):** the exit lines of `summary`, with the condition in words.
- **Embedded steps (6):** the "Embedded scripts" lines of `summary` with their "Why embedded" reason.
- **Coverage (7):** the table R-number → action numbers from section 12 of `SPECS.md` (`project-docs.md`).
- **To do in the Studio (8):** encrypted fields the skill had to leave empty, the author placeholders `<First Name>` / `<Last Name>` / `<Company>` if the user gave no name, job parameters and custom variables to create.
- **Assumptions (10):** the lines under "Assumptions to verify" of `summary` (the same as the `[NOTE] Assumption` lines of `build`), plus what you assumed yourself about the task.
- The full test plan stays a request of its own (`/bds-cook-testplan`); section 9 holds the short F5 tests.
