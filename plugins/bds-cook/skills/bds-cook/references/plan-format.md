# Plan format and generator

A **plan** is a short text file (`Name.bdsplan`, UTF-8) that says what a script does. `scripts/bds_tool.py build` turns it into the `.bds`. The generator adds everything that is easy to get wrong by hand: element order, XML escaping, bitmasks, the Studio's exact line layout, ISO-8859-1 and CRLF. The same tool turns any `.bds` back into a plan.

```
python scripts/bds_tool.py new     Name.bdsplan --title "…" --description "…" [--recipe NAME --set "Name=value"]
                                                            start a plan from the standard template or a recipe
python scripts/bds_tool.py build   Name.bdsplan Name.bds    plan -> .bds, checked, written only with 0 errors
python scripts/bds_tool.py plan    Old.bds [Old.bdsplan]    .bds -> plan (lossless)
python scripts/bds_tool.py explain File                     numbered outline of a .bds or a plan
python scripts/bds_tool.py diff    Old New                  list "before -> after", action by action
python scripts/bds_tool.py fields  [TYPE]                   all types, or fields/defaults/option names of one type
python scripts/bds_tool.py summary File                     facts for the hand-over sheet: parameters, inputs, exits, open fields
python scripts/bds_tool.py handover HANDOVER.md --script F  hand-over sheet against its fixed form (SKILL.md section 9)
python scripts/bds_tool.py migrate Old.bds New.bds --schema 2620    switch the format version only
```

`new`, the header, the sections and the `[[placeholders]]` are described in `standards.md`, the recipes in `recipes.md`. The example below shows the bare format without the standard header.

## Example

```
bds-plan 1
Script
  Name: 7-Zip install
  Version: 1.0
  Author: Felix Förster // IT Solutions
  Comment: Installs 7-Zip silently

Comment === CHECK ===
EvalVar
  VARNAME: App
  SOURCE: InstalledSoftwareInfo
  Name: 7-Zip*
Conditional {App} = FOUND
    EndBDS
      RETURNMESSAGE: 7-Zip is already installed
      RETURNMODESTR: success
ShowMsg
  CONTENT: 7-Zip is being installed, please wait.
  OPTIONS: timeout, foreground
  TIMEOUT: 60
SetVar Msi = {DIP}\7-Zip\7z-x64.msi
LaunchProcess
  COMMAND: msiexec.exe
  PARAM: /i "{Msi}" /qn /norestart
  RETURNCODES: 0;3010
  VARNAME: ExitCode
  ignore_error: 1
Conditional {BDScript.LastResult} = FAILED
    EndBDS
      RETURNMESSAGE: Installation failed, code {ExitCode}
      RETURNMODESTR: error
SetX64Mode on
RunEmbeddedScript
  SCRIPTLANGUAGE: PowerShell
  SCRIPT:
    | $exe = 'C:\Program Files\7-Zip\7z.exe'
    | if (Test-Path -LiteralPath $exe) { exit 0 }
    | exit 1
    |
EndBDS
  RETURNMESSAGE: 7-Zip installed
  RETURNMODESTR: success
```

## Rules

1. **First line** is `bds-plan 1`. Lines starting with `#` are notes to yourself and do not reach the script (a `Comment` action does). Blank lines are free.
2. **`Script` block** (optional, once, before the first action): `Name`, `Version`, `Author`, `Vendor`, `Comment`. `LastChange` is set by `build` to the current time; leave it out. (`plan` writes the `LastChange` of the file it read, for your information; `build` ignores that line unless you pass `--keep-lastchange`.) `Schema: 2620` writes the format version of baramundi 2026 R2 instead of 2420 (`build --schema 2620` does the same without touching the plan); see `/bds-cook-migrate` in `commands.md` for what is known about 2620. `HideProgress: 1` = script property „Fortschritt ausblenden“ (hide the progress window; writes `<RUNOPTIONS HideProgress="1"/>`, confirmed test 7.1).
3. **One action** = one line starting with the type (`ShowMsg`, `SetVar` …), **without a colon**. Its fields follow on indented lines as `NAME: value`. Field names are the XML element names from the section references, in exactly that spelling (`VARNAME`, `RETURNCODES`, `ARGEUMENT`). `fields TYPE` lists them.
4. **Values are literal up to the end of the line.** No quotes around them, no escaping, no XML entities: write `<`, `&`, `"`, `'`, `\` and umlauts as they are. Blanks at the start and end are dropped.
5. **Several lines:** `NAME:` alone on its line, then every line of the value with `| ` in front. A last line that is only `|` gives the final line break (scripts end with one). Blank lines inside the value also get their `|`.
6. **Exact value:** `NAME:= "…"` takes a JSON string as it is (leading blanks, tabs, control characters). **From a file:** `NAME:< path` reads the value from a UTF-8 file relative to the plan, e.g. `SCRIPT:< install.ps1` for a long PowerShell script.
7. **A field you leave out gets its default** (`fields TYPE` shows it). Fields without a default are required; `build` names every missing one.
8. **Names instead of numbers.** Where `fields TYPE` shows names, use them: `OPTIONS: timeout, foreground`, `REGISTRY: HKLM`, `DRIVE: M`, `RETURNMODESTR: error`. Several options are joined with `, `. Numbers still work, also mixed for bits without a name (`OPTIONS: local, 2`). A name with `?` is an **assumption**: `build` lists it as a note, pass that on as "please verify in the Studio".
9. **Indentation is `level`.** Actions that belong to a `Conditional`, a `Subroutine` or a grouping `Comment` are indented deeper than it (4 blanks per step). Never write `level` yourself.
10. **One-line forms:** `Comment text`, `Label Name`, `GotoLabel Name`, `Subroutine Name`, `CallSubroutine Name`, `DeleteFiles path`, `DeleteFolder path`, `RemoveShare Name`, `SetX64Mode on`, `KeyboardMouseLock true`, `RegisterComponent path`, `SetVar Name = value`. If the value does not fit on one line, give it as a field below instead.
11. **Conditions:** `Conditional operand1 OPERATOR operand2` with one of `= <> > < >= <= STARTSWITH ENDSWITH CONTAINS MATCHES DOESNOTMATCH`, written plainly (`<>`, not `&lt;&gt;`). `options:` below it, default `case-sensitive`; `0` for text where case does not matter, `version` for version numbers. If an operand itself contains ` = ` or the like, use the fields `op1:`, `op:`, `op2:`.
12. **Flags of every action**, only when they differ from the default: `ignore_error: 1`, `logging_enabled: 0`, `breakpoint: 1`. `comment: 1` comments an action out (the Studio shows it grey and does not run it). `condition: {Mode} = test` below any action gives that one action its own condition; several actions under one condition belong in a `Conditional`.
13. **Parameter lists** (`EvalVar`, `Wait`, `Acl`): one line per parameter under the action, by its name (`Key:`, `Registry:`, `Value:`). An empty parameter is written `Index:`. The generator sorts them.
14. **`Raw`** holds an action as XML text, for building blocks the schema does not know (GUI actions) and for actions `plan` keeps verbatim:
    ```
    Raw
      XML:
        | <ACTION type="…" level="0" …>
        | …
        | </ACTION>
    ```
    Do not write new actions as `Raw` if the type is in `fields`.
15. **Placeholders** `[[Name]]` come from the templates and recipes and are filled by `new`. One that is left stops `build`; fill it with the real value, never with a guess. `#@body` in a template or recipe separates the header from the body; `new` uses it to join the two and does not write it into the plan.
16. **Not possible:** characters outside ISO-8859-1 (`€`, `–`, `„“`, `…`, emoji): `build` names the line; replace them. Encrypted values cannot be generated: leave `PASSWORD` empty and omit `ACCOUNT` of MountShare (the generator then writes the Studio's "no account" value), see SKILL.md rule 5.

## Reading the output of `build`

- `[PLAN] line N …` – the plan itself is wrong (unknown field or name, missing field). Nothing was written. Fix the plan line.
- `[ERROR] Action N (Type), plan line L: …` – the checker rejects the script. Nothing was written. Fix plan line L.
- `[RISK]` / `[NOTE]` – the file was written; report risks and notes to the user as in a review.
- `saved: …` – the `.bds` exists and passed the check. A previous file with other content is kept as `.bak-<time>`; `build … --no-backup` skips that, for rebuilding your own fresh output. Do not hand over `.bak` files.
- `[NOTE] Assumption: …` – a name or form the script uses is only assumed. `check` on the finished file and `summary` list the same lines; pass them on as "please verify in the Studio".

`explain` numbers the actions exactly as `check` and `build` do ("Action N"), so findings, explanations and change lists can refer to the same numbers.

## Changing an existing script

1. `plan Old.bds Work.bdsplan` – every action the generator can reproduce byte for byte becomes editable fields.
2. Change only the lines the change needs; add, move or delete actions as whole blocks.
3. `build Work.bdsplan New.bds` – untouched actions come out **byte-identical**. Build to a new file name; the original stays as it is.
4. `diff Old.bds New.bds` – gives the list of changes for the user ("before -> after" per action; unchanged actions are counted, not listed).

If `plan` reports actions "kept verbatim as Raw" that only differ in layout (scripts written by hand or by an older skill version), run `plan --normalize` when one of them has to be changed. Content stays the same; their layout becomes what the Studio writes, and `diff` shows them as "layout only". Actions kept as Raw for another reason (unknown type, missing or unknown elements, binary data) are changed inside the XML text, following the section reference.

A script header with elements the plan does not model (for example the write lock of scripts maintained by baramundi, `base-structure.md`) comes out of `plan` as a multi-line field `Header` in the `Script` block: the header verbatim from `<baramundiDeployScript …>` to `<ACTIONS>`. Leave it as it is; `build` writes it back unchanged and only puts in the values of `Schema`, `LastChange`, the `INFO` fields and `LoadInstallIni`. If `plan` reports "VENDOR SCRIPT", do not modify the script at all (`SKILL.md`, Review).

## Without Python

If no code can be run, write the XML by hand from the section references and `base-structure.md` (ISO-8859-1, CRLF, escaping, element order) and say that the file was not checked by the tool.
