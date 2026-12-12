# Section: Program flow („Programmfluss“)

> **Status:** XML structure **confirmed** by Felix Förster // IT Solutions' export `examples/Gesamt.bds` (08.12.2026, 2026 R1). Meanings from the baramundi help. Numeric values of bitmasks and selection lists are, where marked, **assumption** until tested. Common attributes, conditions and variable syntax see `base-structure.md`.

| Action | `type` | Elements |
|---|---|---|
| Comment („Kommentar“) | `Comment` | `VALUE`. **Note:** has `comment="1"` in the ACTION header |
| Label („Sprungmarke“) | `Label` | `NAME` (unique) |
| Go to label („Gehe zu Sprungmarke“) | `GotoLabel` | `NAME` |
| Subroutine („Unterroutine“) | `Subroutine` | `NAME`; its actions follow indented (`level` +1). **Confirmed (test 1.1, 08.12.2026):** in the normal flow the whole subroutine block is skipped; it only runs via `CallSubroutine`. It may stand before or after the call. An `EndBDS` inside a subroutine ends the whole script, not only the subroutine (confirmed, test 4.1, 09.12.2026). |
| Call subroutine („Unterroutine ausführen“) | `CallSubroutine` | `NAME` |
| Conditional group („Bedingungsgruppe“) | `Conditional` | empty `<DATA>` + `<CONDITION>` (see below) |
| End script („Skript beenden“) | `EndBDS` | `RETURNMESSAGE`, `RETURNMODESTR`, `RETURNCODESTR` |
| Include bDS („bDS einbinden“) | `IncludeBDS` | `FILENAME`, `DATERESOLVED`, `FILENAMERESOLVED`, `RESOLVINGMACHINE`, `RESOLVEERROR` |

## Conditional group
```xml
<ACTION type="Conditional" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
</DATA>
<CONDITION op1="{ExitCode}" op="=" op2="0" options="1"/>
</ACTION>
```
The actions that only run when the condition is true follow with `level` +1 (confirmed by the successfully tested `examples/Internet-Speedtest.bds`: `EndBDS` with level 1 under a `Conditional`).

`op` (confirmed): `=`, `&lt;&gt;`, `&gt;`, `&lt;`, `&gt;=`, `&lt;=`, `STARTSWITH`, `ENDSWITH`, `CONTAINS`, `MATCHES` (equals with wildcards), `DOESNOTMATCH`. Escape in XML!
`options` **confirmed (test 1.1, 08.12.2026):** bit 1 (value 1) = **case-sensitive**. 0 and 2 = `abc` equals `ABC`; 1 and 3 = not equal. Bit 2 (value 2) = „Vergleichsmethode“ **„Versionsnummer“** (confirmed by dialog screenshots for 2 and 3, 08.12.2026). Bit 1 is the checkbox „Bei Textvergleichen Groß-/Kleinschreibung beachten“. The label of the other comparison method (0/1) is not yet seen. Dialog title: „Bedingung“ with Operand 1, „Vergleichsoperator“, „Vergleichsmethode“, Operand 2.
For simple values the method made no difference in the test: numbers and versions were recognised with every `options` value: `10 > 9` and `1.10 > 1.9` were true with 0, 1, 2 and 3 (so not a plain text comparison).
Rule for the skill: text comparisons where case does not matter (user input, `SelectedText`, paths, names) → `options="0"`. Exact values (`SUCCESS`, `FAILED`, `FOUND`, numbers, exit codes) → `options="1"` (the value seen in exports) is fine. Version numbers (`1.10` vs `1.9`, file versions) → set bit 2 explicitly (`options="2"`, or 3) so the intent is visible.
**Condition on a normal action (confirmed, test 5.1, 09.12.2026):** any action can carry its own condition (ribbon „Bedingungen“, same dialog „Bedingung“). It is stored exactly like the condition of a group, as `<CONDITION op1="…" op="…" op2="…" options="…"/>` after `</DATA>`; the Studio saved such a file byte for byte as the generator wrote it. The action runs only when the condition is true (`1 = 2` skipped it, `1 = 1` ran it). In a plan: `condition: {Mode} = test` below the action. On a `Comment` the Studio shows „(nicht unterstützt)“ in the condition column. Use it for a single action; several actions under one condition belong in a `Conditional` group.

## End script
`RETURNMODESTR` („Modus“): 0 with error · 1 with success („Beenden mit Erfolg“) · 2 with return value. **Confirmed (dialog screenshot, 08.12.2026):** a script generated with 1 shows „Beenden mit Erfolg“; 2 was confirmed earlier, 0 is the remaining mode and is the one used in the tested scripts. `RETURNMESSAGE` („Rückgabetext“) appears in the job details. `RETURNCODESTR` („Rückgabewert“) is a free text field, so a number or a variable like `{ExitCode}` fits; the dialog greys it out unless the mode is "with return value".
```xml
<ACTION type="EndBDS" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
<RETURNMESSAGE>Software is not installed</RETURNMESSAGE>
<RETURNMODESTR>0</RETURNMODESTR>
<RETURNCODESTR></RETURNCODESTR>
</DATA>
</ACTION>
```

## Patterns
- **Error handling:** action with `ignore_error="1"` → `Conditional` `op1="{BDScript.LastResult}" op="=" op2="FAILED"` → indented `EndBDS` with error. **Exception (confirmed, test 6.1):** a calculated expression that fails still reports `SUCCESS`; check its result for `<Invalid expression>` instead (`expressions.md`).
- **Uninstall:** `EvalVar` `InstalledSoftwareInfo` (in both lists, 32 and 64 bit: `variables.md`) → `Conditional` `{App}` <> `FOUND` → `EndBDS` success; then `LaunchProcess` `cmd.exe` `/c "{App.UninstallString} <silent options>"`. Complete flow: recipe `uninstall`.
- **Loop:** `Label` → actions → `EvalVar` `Expression` (counter +1) → `Conditional` → indented `GotoLabel`. Complete wait-and-retry flow: recipe `wait-retry` (ran in test 4.1, 09.12.2026). **Confirmed (test 1.7, 08.12.2026):** counter 0 → 3 with `{Zaehler}+1` and `{Zaehler} < 3`.
- **How the message appears in the job (confirmed, test 5.2, 09.12.2026, job view of the Management Center):** the job line shows the result ("Successfully finished" for success) and below it „Skript benutzerdefiniert beendet: “ followed by `RETURNMESSAGE`.
- **Result from PowerShell as job message:** see `examples/Internet-Speedtest.bds` (script writes a text file → `EvalVar` `TextFile` → `EndBDS` with `{Result}`).

## Include bDS (`IncludeBDS`)

Export 08.12.2026. Only `FILENAME` is set by the user (path to the .bds file to include). The other four fields are filled by the Studio when it resolves the file; write them empty (`DATERESOLVED` = `0`). Whether `{Var}` works in `FILENAME` and how the included steps appear (`is_included="1"`) is **open**.

```xml
<ACTION type="IncludeBDS" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
<FILENAME>C:\Scripts\Common.bds</FILENAME>
<DATERESOLVED>0</DATERESOLVED>
<FILENAMERESOLVED></FILENAMERESOLVED>
<RESOLVINGMACHINE></RESOLVINGMACHINE>
<RESOLVEERROR></RESOLVEERROR>
</DATA>
</ACTION>
```
