# Section: System functions („Systemfunktionen“)

> **Status:** XML structure **confirmed** by Felix Förster // IT Solutions' export `examples/Gesamt.bds` (08.12.2026, 2026 R1). Meanings from the baramundi help. Numeric values of bitmasks and selection lists are, where marked, **assumption** until tested. Common attributes, conditions and variable syntax see `base-structure.md`.

## Start process („Prozess starten“) — `LaunchProcess`
```xml
<ACTION type="LaunchProcess" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
<COMMAND>msiexec.exe</COMMAND>
<PARAM>/i &quot;{DIP}\App\setup.msi&quot; /qn</PARAM>
<RETURNCODES>0</RETURNCODES>
<VARNAME>ExitCode</VARNAME>
<PIDVARNAME></PIDVARNAME>
<OPTIONS>1</OPTIONS>
</DATA>
</ACTION>
```

| Element | Meaning |
|---|---|
| `COMMAND` / `PARAM` | program / parameters (quotes as `&quot;`). A program that does not exist gives `FAILED`, and the `VARNAME` variable keeps the value it had before (confirmed, test 5.1, 09.12.2026): set it to a known value first if you read it afterwards |
| `RETURNCODES` | success return codes, several separated by `;` (e.g. `0;3010`); see the note on separators under RunEmbeddedScript |
| `VARNAME` | return code into variable (only with wait). **Confirmed (test 1.7, 08.12.2026):** `cmd.exe /c exit 3010` with `OPTIONS` 1 and `RETURNCODES` `0;3010` → `SUCCESS`, variable = `3010`. **Confirmed (test 4.1, 09.12.2026):** `COMMAND` may be a variable (`{Cmd}`); an exit code outside the list gives `FAILED` and the variable still holds the code; a command line kept in a variable runs through `cmd.exe` with `PARAM` `/c "{UninstallString} {SilentOptions}"`, also when the string itself starts with a quoted path |
| `PIDVARNAME` | process ID into variable (only without wait) |
| `OPTIONS` | observed 1, 3, 5 (with wait) and 2 (without wait, with PID). Bit 1 = wait for termination: **confirmed (test 1.7, 08.12.2026)**, the exit code only arrives in `VARNAME` because the action waited. **Assumption:** start behaviour 0 normal, 2 minimised, 4 hidden – **verify** |

## Terminate process („Prozess beenden“) — `TerminateProcess`
`NAME` (name or PID), `OPTIONS`, `RETURNCODE` („Returncode setzen“). Dialog title „Prozess terminieren“.
`OPTIONS` bit 1 = „Fehler, wenn Prozess nicht existiert“ (error if the process does not exist), confirmed by dialog screenshots: 1 and 3 ticked, 0 and 2 not (08.12.2026). Bit 2 has no visible setting; do not write it.
**Confirmed (test 1.7, 08.12.2026)** with `ping.exe` (classic Win32 process): by name with `OPTIONS` 1 and by PID (`NAME` = `{PidVar}` from LaunchProcess `PIDVARNAME`) with `OPTIONS` 0 both ended the process; `ProcessInfo` afterwards `NOTFOUND`. So `NAME` accepts a PID and variables.
Earlier run (test 1.1): `notepad.exe` started with `LaunchProcess`, then `TerminateProcess` `NAME` `notepad.exe` `OPTIONS` 1 → `SUCCESS` (so the process was found, bit 1 would have raised an error otherwise), but `EvalVar` `ProcessInfo` afterwards still found the process with the same PID (Windows 11 Store Notepad). (The doubled log lines came from running the step twice by hand, no loop.) This is specific to Windows 11 Store apps (Notepad from WindowsApps); TerminateProcess is reliable for classic processes. For Store apps, check afterwards with `ProcessInfo` (`FOUND`/`NOTFOUND`).

## Embedded CMD („Eingebettetes CMD“) — `RunEmbeddedCmd`
`SCRIPT` (CMD content), `RETURNCODES`, `VARNAME`, `OPTIONS` (1, **open**), `HIDDENEXECUTION` (1 = hidden).
**Confirmed (test 1.7, 08.12.2026):** unlike the WSH languages of RunEmbeddedScript, `RETURNCODES` and `VARNAME` work here: `exit /b 5` with `RETURNCODES` `0;5` → `SUCCESS`, variable = `5`.
**Confirmed (test 5.1, 09.12.2026):** `{Variable}` in the `SCRIPT` text is replaced before the script runs (`echo {Name}>file` wrote the value).

## Embedded script („Eingebettetes Skript“) — `RunEmbeddedScript`
```xml
<ACTION type="RunEmbeddedScript" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
<SCRIPTLANGUAGE>PowerShell</SCRIPTLANGUAGE>
<RETURNCODES>0</RETURNCODES>
<VARNAME>ExitCode</VARNAME>
<SCRIPT>if (Test-Path &quot;C:\temp&quot;) { exit 0 } else { exit 1 }
</SCRIPT>
<HIDDENEXECUTION>1</HIDDENEXECUTION>
</DATA>
</ACTION>
```

`SCRIPTLANGUAGE` (confirmed): `VBScript`, `VBScript (WSH)`, `PowerShell`, `PowerShell Core`, `JScript`, `JScript (WSH)`.

Dialog (screenshots 08.12.2026): language, script text, import, ext. editor, „Unsichtbar ausführen“ (run hidden), „Rückgabewerte bei Erfolg“ (success return codes), „Rückgabewert in Variable“ (return value into variable).
**Only with `PowerShell` and `PowerShell Core` can these three fields be edited.** With VBScript, VBScript (WSH), JScript and JScript (WSH) they are greyed out (hidden fixed on, return codes fixed `0`, no variable). Rule for the skill: if a return value is needed in a variable, use PowerShell; with the other languages leave `VARNAME` empty and `RETURNCODES` 0. No `OPTIONS`. Script text XML-escaped (`&quot;`, `&apos;`, `&lt;`, `&amp;`). Exit code via `exit n` or `WScript.Quit(n)` (WSH variants).
**Variables in the script (confirmed by run 08.12.2026):** `{Var}` is replaced by its value before execution (`exit {Number}` returned 7). `@Var@` is **not** replaced. Always use `{Var}`; Felix Förster // IT Solutions' older examples with `@Var@` are wrong.

**`RETURNCODES`:** **confirmed (test 1.1, 08.12.2026):** `0;7`, `0,7` and `*` (any code) all accept exit code 7; `0` alone rejects it. The skill writes `;` (as in Studio exports) and uses `*` only when every exit code counts as success. The `VARNAME` variable receives the exit code also when the code is rejected. An exit code outside the list aborts the script with „Der zurückgegebene Returncode [#n] ist nicht gültig“ (unless `ignore_error="1"`).

**Variables inside quotes (confirmed (test 1.1, 08.12.2026)):** `{Var}` is replaced in single quotes (`'{Var}'`) as well as in double quotes. The replacement is plain text, so the value's own characters can break the PowerShell code: a value with an apostrophe (`O'Brien`) inside `'...'` caused a parse error (exit code 1). Rules:
- Fixed, known values without `'` (paths from the script, numbers, `SUCCESS`): single quotes `'{Var}'` are fine (no `$` or backtick expansion).
- Free text or values the script does not control (user input, names, `{Client}` data): use a single-quoted here-string. `@'` and `'@` must each stand alone on their line:
  ```
  $name = @'
  {Var}
  '@
  ```
  (**confirmed (test 1.7, 08.12.2026)** with `O'Brien`: exit 0). Double quotes also worked for `O'Brien`, but would break on `"`, `$` or backtick in the value. Avoid double quotes for such values: `$`, backtick and `"` in the value would be interpreted.

Tested pattern for passing text back: PowerShell writes a text file into `{%TEMP%}`, then `EvalVar` `TextFile` reads it (see `examples/Internet-Speedtest.bds`).

## Wait („Warten“) — `Wait`
`TYPE` `Duration` with property `Duration` (seconds), or `ProcessTermination` with `Duration`, `Process`, `Timeout`. **(test 1.7, 08.12.2026):** both run; `ProcessTermination` for a process that does not exist returns `SUCCESS` right away.
**Confirmed (test 5.1, 09.12.2026):** `Duration` accepts a variable: with `{WaitSeconds}` = 3 the step took 5 seconds measured from outside, including two PowerShell starts, and returned `SUCCESS`.
```xml
<ACTION type="Wait" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
<TYPE>Duration</TYPE>
<Properties><PropertyEntry><Param>Duration</Param><Value>15</Value></PropertyEntry></Properties>
</DATA>
</ACTION>
```

## Register component („Komponente registrieren“) — `RegisterComponent`
`<NAME unregister="true">C:\Path\component.dll</NAME>` – attribute `unregister="true"` = unregister (confirmed). `unregister="false"` = register (**confirmed (test 1.7, 08.12.2026)**, `scrrun.dll` → `SUCCESS`).

## Set display mode („Anzeigemodus setzen“) — `SetDisplayMode`
`XRESOLUTION`, `YRESOLUTION`, `COLORDEPTH` (8/16/24 observed), `REFRESHRATE` (60/70 observed).
**(test 1.7, 08.12.2026):** with variables (`{DM_X}` …) in these fields the log showed „Auflösung setzen auf 0x0, 0 bit Farbtiefe, 0 Hz“ and still `SUCCESS`: the fields are **not** variable-replaced (read as 0). Write fixed numbers only. Whether 0 means "keep current value": **open**. **Test 1.8 (Studio F5, 08.12.2026):** fixed numbers 1024x768/32/60 are logged correctly („Auflösung setzen auf 1024x768, 32 bit Farbtiefe, 60 Hz“) and return `SUCCESS`, but the resolution read via WMI stayed unchanged (VM session). Whether the Studio skips the change like the keyboard lock, or the VM ignores it: **open**. **As a job (System account, VM, test 1.8):** both SetDisplayMode steps returned `FAILED` and the resolution stayed unchanged. So in a normal job running as System the action does not work, at least on a VM. Do not use it in scripts without a test on the target hardware; always set `ignore_error="1"` and do not rely on the result.

## Set x64 mode („x64-Modus setzen“) — `SetX64Mode`
`MODE` 1 = enabled, 0 = disabled (confirmed). **Confirmed (test 1.7, 08.12.2026):** with `MODE` 1, `EvalVar` `Registry` HKLM `ProgramFilesDir` returned `C:\Program Files`; with `MODE` 0 `C:\Program Files (x86)`. So bDS runs 32-bit and x64 mode switches the registry view (and presumably file system redirection). **Confirmed (test 4.1, 09.12.2026):** embedded PowerShell runs as a 32-bit process without x64 mode and as a 64-bit process between `SetX64Mode on` and `off` (`[Environment]::Is64BitProcess` False / True). `EvalVar` `InstalledSoftwareInfo` sees only 32-bit products without x64 mode and only 64-bit products with it (`variables.md`). **Confirmed (test 4.2, 09.12.2026):** `LaunchProcess` `cmd.exe` starts the 32-bit `cmd.exe` without x64 mode (`%PROCESSOR_ARCHITECTURE%` = `x86`) and the 64-bit one in x64 mode (`AMD64`). Environment variables follow the mode too: `{%ProgramFiles%}` is `C:\Program Files (x86)` without and `C:\Program Files` with x64 mode. `SetX64Mode off` when the mode is already off returns `SUCCESS`.

## Edit permissions („Berechtigungen bearbeiten“) — `Acl`
`OBJECT`, `OBJECTTYPE`, `ACTIONTYPE`, `Properties`.
- `OBJECTTYPE`: 1 file · 2 folder · 3 registry (OBJECT with hive in plain text, e.g. `HKEY_CURRENT_USER\Software\…`) · 4 printer (confirmed from the objects).
- `ACTIONTYPE` (confirmed via list display): 1 set permissions · 2 add permissions · 3 deny permissions · 4 remove all permissions (trustee only).
- Properties: `Trustee`, `TrusteeSID` and per object type rights with 0/1: file `FullRight ChangeRight ReadExecuteRight ReadRight WriteRight`; folder additionally `ListFolderRight RecursiveDirectories RecursiveFiles`; registry `FullRight ReadRight RecursiveDirectories`; printer `FullRight ManageDocumentsRight ManagePrinterRight PrintRight`.
- **Confirmed (test 1.7, 08.12.2026):** folder, `ACTIONTYPE` 2, trustee `Benutzer` / `S-1-5-32-545`, List+ReadExecute+Read+Write = 1 → ACL shows Users = Write, ReadAndExecute, Synchronize / Allow.
- **Confirmed (test 5.1, 09.12.2026):** `OBJECT`, `Trustee` and `TrusteeSID` accept `{Variable}`. Folder, `ACTIONTYPE` 2, `ChangeRight` + `ListFolderRight` + `ReadExecuteRight` + `ReadRight` + `WriteRight` = 1, `RecursiveDirectories` and `RecursiveFiles` = 1 → explicit entry for `S-1-5-32-545`: Modify, Synchronize / Allow / inherited by subfolders and files. The Studio itself saves folder + add with the same ten parameters as folder + set.
- `TrusteeSID` comes from the AD dialog; the skill may leave it empty or use well-known SIDs (e.g. `S-1-1-0` Everyone, `S-1-5-32-545` Users).

## Keyboard and mouse lock („Tastatur- und Maussperre“) — `KeyboardMouseLock`
`<KEYBOARDMOUSELOCK>true</KEYBOARDMOUSELOCK>` lock, `false` unlock. **(test 1.7, 08.12.2026):** in Automation Studio (F5) the step is skipped with „Das Aktivieren/Deaktivieren der Tastatur- und Maussperre wird im Automationstudio nicht durchgeführt.“ and `SUCCESS`; effect only testable as a job. **Confirmed as a job (test 1.8, 08.12.2026):** the job log shows „Tastatur und Maus werden deaktiviert“ / „… wieder aktiviert“, and keyboard and mouse were really locked for the 5 seconds in between. Always unlock again, also in the error path.
