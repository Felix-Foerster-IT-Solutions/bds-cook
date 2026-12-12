# Review checklist (review mode and self-check)

Order: file first, then structure, then logic, then building blocks. Points marked ⚙ are checked automatically by `scripts/bds_tool.py check`; the rest by hand.

Severity: **E** = error (import fails, the script aborts, or a step is certain not to do its job), **R** = risk (may not do what is wanted), **N** = note.

## File
- ⚙ E: Encoding ISO-8859-1, not UTF-8 (typical symptom: `Ã¤` instead of `ä` in the Studio). XML header declares `ISO-8859-1`.
- ⚙ R: Line endings CRLF.
- ⚙ E: Well-formed XML; unescaped `<`, `&`, `"` in texts, scripts, HTML and `op` attributes.
- ⚙ E: Root `baramundiDeployScript` with `Version`, containing `META` and `ACTIONS`.
- ⚙ N: a `Version` the tool does not know, i.e. neither 2420 nor 2620 (older script: open and save it in the Studio).
- ⚙ E: No binary data / control characters in content. Exception: a ShowMsg image (FORMAT 3) as the Studio exports it (⚙ N: keep the file byte-exact; `open` refuses to turn it into a text draft).
- ⚙ N: Embedded script with UTF-8 bytes (imported .ps1 in the old format): keep byte-exact, do not re-encode.
- ⚙ N: Script maintained by baramundi (`MANAGEDSOFTWAREWRITELOCK` True, "Vendor"): review only against its purpose, no standards findings, never change it; suggest an own script for adaptations.
- ⚙ N: Header elements without reference: keep them (`plan`/`build` do); ask what they are only if the change touches them.

## Action header
- ⚙ E: Every `ACTION` has `type` and the attributes `level breakpoint ignore_error comment is_included logging_enabled`, values 0/1 (level ≥ 0).
- ⚙ R: `breakpoint="1"` left in a production script.
- ⚙ N: `comment="1"` on an action that is not a `Comment`: it is commented out and does not run (confirmed). Ask whether that is intended.
- ⚙ R: `logging_enabled="1"` on steps with passwords or accounts (automatic for `SetVar` whose name contains pass/pwd/kennwort/secret/token/credential).
- ⚙ N: Unknown `type` (GUI action or building block without reference) → review only functionally, do not change.

## Structure and flow
- ⚙ E: Element names, element order and elements after `<DATA>` exactly as in the Studio export (`scripts/bds_schema.json`, built from Studio exports); typos get a suggestion.
- ⚙ E/R: Values against the schema: fixed values, allowed values, unknown bits (R); bits whose meaning is only assumed or open (N, list them for verification).
- ⚙ R: `Properties` sorted by `Param`, no duplicates, only `Param` names known for that source/type.
- ⚙ E: `level` starts at 0 and rises by at most 1 per action.
- R: Actions after `Conditional` / `Subroutine` that should belong to it but are not indented (or vice versa).
- ⚙ R: Action indented under something that is not a `Conditional` / `Subroutine` (comments under comments are fine, e.g. a header block).
- ⚙ R: Condition on a `Comment` or `Label` (has no effect on the following actions).
- ⚙ E: Every `GotoLabel` has a `Label` of the same name; label names unique.
- ⚙ E: Every `CallSubroutine` has a `Subroutine` of the same name.
- ⚙ R: Endless loop: backwards `GotoLabel` on level 0 without condition (by hand: with condition but without counter).
- ⚙ R: Code after an unconditional `EndBDS` on the same level is never reached (a following `Label` or `Subroutine` is fine).
- ⚙ R: Two consecutive `Conditional` on the same variable, and the first branch changes that variable: the second branch runs too.
- N: Subroutines in the middle of the flow are skipped there (confirmed), so this is no error; for readability suggest grouping them at the end.
- R: Version comparison without bit 2 (`options` 2 or 3, „Versionsnummer“).
- R: `TerminateProcess` / service action where a missing process or service is normal, but the error option is on (TerminateProcess: bit 1 set; services: bit 2 not set).
- R: Text `Conditional` (user input, names, paths) with `options="1"` (case-sensitive) where case should not matter → `options="0"`.

## Variables
- ⚙ E: `@Var@` syntax (not replaced) → `{Var}`.
- ⚙ E: Braces in name fields (`VARNAME`, `PIDVARNAME`) → without `{}`.
- ⚙ R: Variable used but never set in the script and not a known bMS/system/environment variable → typo or Install.ini? Check similar names especially.
- ⚙ R: Variable used before it is set, in a field or in a condition (order; not reported when a jump after the set leads back to a label before the use).
- ⚙ (no finding): `{0}`, `{1,-10}`, `{2:yyyy-MM-dd}` (PowerShell format items), `{JobParam.…}` (job parameters, `job-parameters.md`), `{Client.…}`, `{Job.…}`, `{Machine.…}` and MSI product codes (`{23170F69-…}`) are not reported as unset. A variable set inside a subroutine is not reported as "used before set".
- R: `SetVar` / `EvalVar` with `OPTIONS` 1 ("do not overwrite") in a loop or when reused.
- R: `{VAR.COUNT}` is the highest index, not the count.
- ⚙ E/R/N: Calculated expressions (`EvalVar` `Expression`): syntax, statements, unsupported or dangerous functions (`MsgBox`, `InputBox`, `CreateObject`, `Eval`), bare names without `{}`, text variables without quotes, `+` with text, decimal comma, locale-dependent results; the full list is at the end of `expressions.md`.
- ⚙ R: Expression fed from outside (registry, file, user input, job parameter): in 2026 R1 the value runs as code (confirmed). By hand: is the input checked first, and is the result compared with `<Invalid expression>` afterwards? The action reports `SUCCESS` even on an error, so `ignore_error`/`LastResult` do not catch it (`expressions.md`, "Errors").

## Error handling
- R: `ignore_error="1"` without a following check of `{BDScript.LastResult}` or the return variable.
- ⚙ R: `msiexec` with wait but without `3010` in `RETURNCODES` (by hand: other programs whose codes do not match).
- ⚙ N: `LaunchProcess` with wait whose exit code is neither checked (`RETURNCODES`) nor stored (`VARNAME`).
- ⚙ R: Embedded script with „Unsichtbar ausführen“ off (`HIDDENEXECUTION` 0).
- ⚙ N: Longer PowerShell without `trap` / `try`.
- ⚙ E: PowerShell syntax error (only when `pwsh` or `powershell` is installed where the tool runs; **confirmed on Windows, test 2.7, 09.12.2026**: a missing bracket is found with line number, a sound script passes). Where no PowerShell is available (claude.ai, Linux), the tool runs a simple check instead (⚙ R: brackets that do not match, strings, here-strings and block comments that never end, text after `@'`/`@"`, a here-string end not at the start of its line) and says so: read the rest of the script yourself and say that the full check is open.
- ⚙ R: `RETURNMESSAGE` with a PowerShell variable (`$x`): bDS only replaces `{Var}`.
- ⚙ R: Embedded script with `VARNAME` or `RETURNCODES` other than `0` in a non-PowerShell language (no effect).
- R: `UserInput` result used without handling `CANCEL` (closing with X or timeout with default „Abbrechen“ gives `CANCEL` and `SUCCESS`).
- R: PowerShell `'{Var}'` where the value can contain an apostrophe (free text, user input) → single-quoted here-string.
- R: `CreateFile` `OPTIONS` 0 on a file that may exist (action fails) or `OPTIONS` 2 without a leading line break when lines are expected.
- N: `EndBDS` without a meaningful `RETURNMESSAGE`.

## Environment
- ⚙ N / R: 64-bit paths (`System32`, `HKLM\Software` without `WOW6432Node`) without a preceding `SetX64Mode` 1 (automatic as note; `C:\Program Files` by hand) The note also covers `EvalVar` `Registry` reading `HKLM\SOFTWARE`.
- R: Network access (UNC, MountShare, download) in x64 mode.
- ⚙ N: Installed software (`EvalVar` `InstalledSoftwareInfo`) looked up in one view only: without x64 mode only 32-bit products are found, in x64 mode only 64-bit products (confirmed). Look in both (`variables.md`) unless the bitness is certain.
- ⚙ N: `CopyFiles` without bit 1 (overwrite): existing files keep their old content and the action still returns `SUCCESS` (confirmed).
- R: An uninstall string of a 64-bit product run without x64 mode when it uses `%windir%\system32` or `%ProgramFiles%`.
- ⚙ N: HKCU (hive `2147483649`) or `{%APPDATA%}`, `{%LOCALAPPDATA%}`, `{%USERPROFILE%}`, `{%USERNAME%}`, `{%HOMEPATH%}`: as a job the script ran as LocalSystem (test 7.1), so these belong to the job account (`HKU\.DEFAULT`, `systemprofile`), not to the logged-on user. By hand: whether the application's security context is a user account. Skipped for server-side actions.
- ⚙ E / R / N: Server-side action (script properties say "server-side", an `EndBDS` with `#DELAYJOB#`, or `check --ssa`): E for `ShowMsg`, `UserInput`, `KeyboardMouseLock`, GUI actions; E for `{JobParam.…}` (SSA jobs have none); E for `#DELAYJOB#` without mode „Beenden mit Erfolg“; R for `#DELAYJOB#` at all (reschedules without limit); R for a relative `IncludeBDS`. By hand: paths and registry are the server's, file in `Serverside` without subfolder, no credentials, time limit set (`server-side.md`).
- R: Language-dependent group names ("Administratoren") instead of SID.
- R: Paths from the admin PC's point of view instead of the client's.

## Building blocks (details in the section files)
- ⚙ ShowMsg: `FORMAT` 0–3; `TIMEOUT` ≥ 10; influence bits only 0/6/14.
- ⚙ UserInput: 1–5 buttons; `USERINPUTDEFAULTCHOICE` 2 or 10000–10004 and pointing to an existing button; `USERINPUTUSETIMEOUT` `true`/`false`; `USERINPUTTIMEOUT` a number from 1 to 65535, never a variable (E); `USERINPUTICON` 16/32/48/64.
- ⚙ Conditional: `op` from the allowed list.
- ⚙ EndBDS: `RETURNMODESTR` 0/1/2; with 2 `RETURNCODESTR` filled.
- ⚙ Services: `TYPE` matches the action (48/49/50).
- ⚙ CreateShortcut: element is called `ARGEUMENT` (sic) (schema check suggests it).
- ⚙ MountShare: `DRIVE` 0 or 65–90.
- ⚙ RemoveShare: `NAME` must be the share name, not a UNC path (UNC returns SUCCESS but deletes nothing, test 1.8).
- ⚙ R: DeleteUser with bit 4 (delete profile) fails and keeps the account if the user never logged on; prefer local `OPTIONS` 3.
- ⚙ Registry: `REGISTRY` is a known hive constant (2147484162 from other sources: N, not confirmed); `REGKEY` without hive.
- ⚙ E: `DeleteGroup` on a built-in group (Administrators, Users, Domain Admins …).
- ⚙ E: `CreateUser` `PASSWORD` in plain text (by hand: other account fields).
- ⚙ R: Password typed into a command line or an embedded script: `net use … password /user:`, `net user name password /add`, `ConvertTo-SecureString "…" -AsPlainText`, `schtasks … /rp`, `cmdkey … /pass:`, `PASSWORD=…`. A `.bds` is readable in any editor. Not reported for `*`, a `{variable}` or a switch in that place (by hand: other tools and their password switches).
- ⚙ N: Native first (SKILL.md rule 12): an embedded script without a loop or pipeline filter uses a command a building block does (`Copy-Item`, `Move-Item`, `Remove-Item`, `Set-ItemProperty`, `Start-/Stop-/Restart-Service`, `Stop-Process`, `Start-Sleep`, `Start-Process`, `Invoke-WebRequest -OutFile`, `Expand-Archive`, `New-LocalUser`, `Add-LocalGroupMember`, `New-SmbShare`, `Set-Acl`; CMD `copy`, `del`, `md`, `rd`, `move`, `reg add/delete`, `net start/stop`, `sc delete`, `taskkill`, `timeout`, `net user`, `net localgroup`, `net share`, `net use`, `icacls`, `regsvr32`, `msiexec`). By hand: in scripts with loops, the steps outside the loop; reading commands (`Test-Path`, `Get-ItemProperty`) that only feed a decision the script could make with `EvalVar` + `Conditional`.
- N: Values marked **assumption** in the references → list them in the result for verification in the Studio.

## Standards (`standards.md`; skipped with `--no-standards`)
- ⚙ E: Placeholder `[[Name]]` left in a text, a script property or a condition (in embedded script text: E for the seven standard names, R for others). Stub of the PowerShell template left (`$ = '{_}'`, `<LogFolder>`, `<LogName>`). These two are reported even with standards off; `check --as-template` skips them for template files.
- ⚙ N: No header comment at the start of the script.
- ⚙ N: The flow does not end with an unconditional `EndBDS` (subroutines after it are fine).
- ⚙ N: x64 mode switched on and never switched back.
- ⚙ N: Embedded script without a `Why embedded:` line naming why no building block can do the step.
- N: Sections missing or out of order (SETUP, CHECK, RUN, VERIFY, CLEANUP, EXIT).
- R: A literal path, name or version repeated in several actions instead of one SETUP variable.
- R: No early exit when the target state is already there (second run fails or repeats the work).
- R: Result only "proven" by an exit code, no VERIFY.
- N: `RETURNMESSAGE` that does not say what happened to what.
- R: Embedded PowerShell: exit codes not listed, exit code 1 used for an own result, uncontrolled value in `'{Var}'` or `"{Var}"` instead of a here-string, non-ASCII characters.
- N: Header not updated after a change (version, date, changelog line).
In a review of a script that does not follow the standards, report these as notes and offer `/bds-cook-harden`; they are no errors of a foreign script.

## Result format
Per finding: severity · action no. + display text · what is wrong · why · fix (concrete XML or Studio setting). At the end: list of assumptions to confirm in the Studio.
