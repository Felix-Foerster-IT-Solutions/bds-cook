# bDS base structure (baramundi 2026 R1)

Applies to every bDS script, regardless of building block. Derived from Felix Förster // IT Solutions' exports and the baramundi help, as of 08.12.2026.
Source marking: **confirmed** = confirmed by export, **help** = per baramundi documentation, XML not yet confirmed, **assumption** = guess.

## File conventions

- **Encoding: ISO-8859-1** (Latin-1). Umlauts (ä, ö, ü, ß) are single Latin-1 bytes in the file, not UTF-8. Always encode as ISO-8859-1 when writing, otherwise umlauts break in Automation Studio.
- **Line endings: CRLF** (Windows).
- Escape XML special characters in texts: `&lt;` `&gt;` `&amp;` `&quot;`. The Studio also writes `'` as `&apos;` when it saves (seen in a SetVar value, 08.12.2026); both forms are read correctly.
- File extension `.bds`.

## Skeleton

```xml
<?xml version="1.0" encoding="ISO-8859-1"?>
<baramundiDeployScript Version="2420" LastChange="08.12.2026 17:26:30">
<META>
<INFO Vendor="" Name="" Version="" Author="" Comment=""/>
<STATICVARS LoadInstallIni="1">
<BMSVars></BMSVars>
</STATICVARS>
</META>
<ACTIONS>
  ... one <ACTION> per building block, in execution order ...
</ACTIONS>
</baramundiDeployScript>
```

| Element / attribute | Meaning | Confirmed? |
|---|---|---|
| `Version="2420"` | Format version of 2026 R1 exports. Default for new scripts. `2620` is the version of baramundi 2026 R2: selectable (`Schema: 2620` in the plan, `--schema 2620`, or `schema` in the user file). The two formats differ only in this number; the skill's own Studio tests ran on 2026 R1. | 2420 observed in own exports; 2620 accepted |
| `LastChange` | Timestamp `DD.MM.YYYY hh:mm:ss`, local time. | observed |
| `INFO` Vendor/Name/Version/Author/Comment | Script properties vendor, name, version, author, comment. Empty allowed. | observed + help |
| `<RUNOPTIONS HideProgress="1"/>` between `</META>` and `<ACTIONS>` | Script property „Fortschritt ausblenden“ (hide the progress window). Without the tick the element is missing. Plan: `HideProgress: 1` | confirmed (Studio save, test 7.1, 12.12.2026) |
| (logging) | Further script properties per help; location in the XML **open** | help |
| `<MANAGEDSOFTWAREWRITELOCK>True</MANAGEDSOFTWAREWRITELOCK>` in `META` | Marks a script maintained by baramundi (Managed Software); such scripts often have an older format version (e.g. 2220). Never write it into an own script; never change such a script, build an own one instead. `check` reports it as "Vendor" and skips the standards | observed in 5 Managed Software exports (format 2220), 12.12.2026 |

Header elements the plan does not model are never dropped: `plan` keeps the whole header verbatim in the plan field `Header` (`plan-format.md`), and `check` names them.
| `STATICVARS LoadInstallIni="1"` | Load Install.ini (section `[BMSVARS]`) when debugging. The script properties can name a custom INI instead | help + assumption |
| `BMSVars` | probably the project variables of the script properties (only effective when debugging, override other sources) | assumption |

## Common attributes of every ACTION

```xml
<ACTION type="ShowMsg" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA> ... building-block specific ... </DATA>
</ACTION>
```

| Attribute | Values | Meaning (assumption unless "confirmed") |
|---|---|---|
| `type` | e.g. `ShowMsg`, `UserInput` | building-block type, required |
| `level` | 0, 1, 2 … | **confirmed:** indentation depth in the action list, see "Indentation" |
| `breakpoint` | 0/1 | breakpoint when debugging (ribbon „Haltepunkt umschalten“) |
| `ignore_error` | 0/1 | **confirmed:** ignore error. Left checkbox column (under „Bedingung“) in the action list |
| `comment` | 0/1 | **confirmed:** `1` on the action `Comment` (comment line). On any other action `1` means **commented out**: the Studio shows the line grey with a leading apostrophe and does not run it (confirmed, test 5.1, 09.12.2026) |
| `is_included` | 0/1 | comes from a script included via „bDS einbinden“ (assumption) |
| `logging_enabled` | 0/1 | **confirmed:** 1 = log (default). Right checkbox column „Logging unterdrücken“; ticked → `0` (inverted!) |

Defaults for new steps: `level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1"`.

## Indentation (`level`)

Confirmed by Felix Förster // IT Solutions' test (08.12.2026): every action can be indented in the action list, even simple building blocks like `UserInput`. The depth is only stored in the `level` attribute; there is no enclosing XML element, the actions stay flat in sequence inside `<ACTIONS>`.

- An action is the **parent** of the directly following actions with a higher `level`. The Studio then shows an expand/collapse icon (⊟).
- Example: level 0, 0, 1, 1, 2 → row 2 is parent of 3 and 4, row 4 is parent of 5.
- Rule when generating: `level` may rise by at most 1 from one action to the next (assumption, plausible).
- Per help, a **subroutine** consists of all actions indented directly below it; it ends at the next outdent. Probably the same for **conditional groups** (section program flow).

## Variables (help)

- Overview of all building-block `type` values: see the section files; example file `examples/Gesamt.bds`.
- **Access always with curly braces:** `{WebURL}`. Case-insensitive (`{weburl}` = `{WebURL}`).
- **When setting / as target variable without braces** (`WebURL`). Braces are forbidden in „Variablenname“ fields.
- Windows environment variables also in braces: `{%TEMP%}`. They follow the x64 mode: `{%ProgramFiles%}` gives `C:\Program Files (x86)` without x64 mode and `C:\Program Files` between `SetX64Mode on` and `off` (confirmed, tests 4.1 and 4.2, 09.12.2026).
- **No built-in date or time variable:** `{Date}`, `{Time}`, `{DateTime}` and `{Now}` do not exist, they stay as literal text (test 4.1, 09.12.2026). Take a timestamp from embedded PowerShell (`Get-Date`).
- A GUID in braces (`{23170F69-40C1-2702-2409-000001000000}`) is not a variable and stays as it is, e.g. in `msiexec /x` (test 4.1, 09.12.2026).
- Variables that don't exist are created automatically when set.
- **Undefined variables stay as literal text** (`{R1}` appears verbatim, confirmed). In review watch for typos in variable names.
- `@Var@` is **not** replaced (confirmed), only `{Var}`.
- **Child variables:** `{VAR.Child}`, e.g. `{NOTEPAD++.UninstallString}`, `{P.PID}`.
- **Arrays** (with wildcards): `{VAR.COUNT}` = highest index, single fields `{VAR.<index>.<child>}`.
- **Compound names work:** a variable inside a name is replaced first, so `{App.{i}.DisplayName}` in a loop gives the field of entry `{i}`, and `{Job.{N}}` with `N` = `Creator` gives `{Job.Creator}` (confirmed, test 7.1, 12.12.2026, as a job). bMS variables were filled even when their full name is never written literally in the script.
- `{%ProgramW6432%}` is always `C:\Program Files`, with and without x64 mode (confirmed, test 7.1).
- Variable sources: bMS variables (internal, e.g. `{Client}`, `{bMSPath}`), project variables (debug only), Install.ini, system variables, runtime variables. Not overwritable at runtime: BMAPath, OSType, Domain, Architecture, Arch.
- **`{BDScript.LastResult}`** contains `SUCCESS` or `FAILED` of the last action (baramundi help). Error-handling pattern: action with `ignore_error="1"`, then a condition on `{BDScript.LastResult}` = `FAILED`.
- `ExitCode` is a variable name (Felix Förster // IT Solutions), not a special element. Default return variable of UserInput is `UserInput`.
- **Passwords** never in plain text in the script: bDS files are readable in an editor. Use user-defined variables of type password and suppress logging for the step.

## Conditions (help, XML open)

Almost every action can have a condition (column „Bedingung“, context menu „Bedingung setzen“). The action only runs if the condition is true. Two operands, one operator, comparison method **Standard** or **version number** (understands `1.10.2` > `1.9`). Per the baramundi help, conditions can be combined with logical parameters.

Operators: `=`, `<>`, `>`, `<`, `>=`, `<=`, starts with, ends with, contains, equals (with wildcards), not equals (with wildcards). Wildcards: `*` any number, `?` exactly one character.
Display in the list e.g. `{NOTEPAD++} ist gleich (mit Wildcards) NOTFOUND`.
**XML (confirmed for conditional groups):** after `</DATA>` an element `<CONDITION op1="{Var}" op="=" op2="Value" options="1"/>`. Operator codes and `options` see `program-flow.md`. The same element gives a single action its own condition (**confirmed**, test 5.1, 09.12.2026; see `program-flow.md`).

## Runtime behaviour (help)

- Many building blocks have an `OPTIONS` element with a bitmask; its meaning differs per building block (see section files).
- Parameter lists (`EvalVar`, `Wait`, `Acl`) are `<Properties><PropertyEntry><Param>…</Param><Value>…</Value></PropertyEntry>…</Properties>`, sorted alphabetically by `Param`.
- Encrypted values (passwords, accounts in `CreateUser`, `MountShare`) cannot be produced by the skill.
- The deploy script runs as a **32-bit process**. For the 64-bit registry and the 64-bit `System32` run **„x64-Modus setzen“** (SetX64Mode) first (switch back to x86 for network access if needed). A path written out as `C:\Program Files\…` is the same folder in both modes: a folder and a file created there without x64 mode landed in `C:\Program Files`, not in `C:\Program Files (x86)` (confirmed, test 5.1, 09.12.2026). The mode also decides whether embedded PowerShell and started programs (`cmd.exe`) run as 32-bit or 64-bit processes, what `{%ProgramFiles%}` gives, and which list of installed software `EvalVar` `InstalledSoftwareInfo` sees (confirmed, tests 4.1 and 4.2, 09.12.2026; `system-functions.md`, `variables.md`).
- **Execution context (confirmed, test 7.1, 12.12.2026, job on a Windows client):** the script ran as **LocalSystem** (`whoami` = `nt authority\system`, SID `S-1-5-18`), in **session 0**, not interactive. `{%USERNAME%}` = computer name with `$`, `{%USERPROFILE%}` and `{%APPDATA%}` point to `C:\Windows\system32\config\systemprofile`. A value written to HKCU (hive `2147483649`) landed in `HKU\.DEFAULT` / `HKU\S-1-5-18`, **not** in the logged-on user's hive. So HKCU, `{%APPDATA%}`, `{%LOCALAPPDATA%}` and `{%USERPROFILE%}` reach the account the job runs under (the security context of the application or job), not the person at the device. For per-user settings use a user-context step or write to each profile (`HKU\<SID>`, `C:\Users\<name>`). Whether dialogs (ShowMsg, UserInput) from session 0 reach the logged-on user is not tested here (assumption: baramundi shows them through its agent).
- Paths are always from the **client's** point of view; the registry explorer in the Studio shows the local registry of the admin PC.
- A failing action ends the script with an error, unless `ignore_error="1"`.
- Deleting a non-existent file counts as success (goal-oriented).
- Schema version **2420** came with the option „Unsichtbar ausführen“ (run hidden) for embedded CMD/script.
