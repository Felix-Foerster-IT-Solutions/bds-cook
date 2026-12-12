# Section: Variables („Variablen“)

> **Status:** XML structure **confirmed** by Felix Förster // IT Solutions' export `examples/Gesamt.bds` (08.12.2026, 2026 R1). Meanings from the baramundi help. Numeric values of bitmasks and selection lists are, where marked, **assumption** until tested. Common attributes, conditions and variable syntax see `base-structure.md`.

## Set variable („Variable setzen“) — `SetVar`
```xml
<ACTION type="SetVar" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
<VARNAME>MyVar</VARNAME>
<VALUE>1</VALUE>
<OPTIONS>1</OPTIONS>
</DATA>
</ACTION>
```

| Element | Meaning |
|---|---|
| `VARNAME` | name without `{}` |
| `VALUE` | value, may contain `{variables}` |
| `OPTIONS` | 1 = do not overwrite an existing variable (checkbox „Existierende Variable nicht überschreiben“), 0 = overwrite. **Confirmed (test 5.1, 09.12.2026):** with 1 an existing variable kept its value and a new variable was set |

## Determine variable („Variable ermitteln“) — `EvalVar`
One action; the source is in `SOURCE`, the parameters as a `Properties` list. In the export the `PropertyEntry` items are sorted alphabetically by `Param`; keep it that way when generating.
```xml
<ACTION type="EvalVar" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
<VARNAME>RegExist</VARNAME>
<SOURCE>Registry</SOURCE>
<OPTIONS>1</OPTIONS>
<Properties><PropertyEntry><Param>Key</Param><Value>Software\Vendor\Product</Value></PropertyEntry><PropertyEntry><Param>Registry</Param><Value>HKEY_CURRENT_USER</Value></PropertyEntry><PropertyEntry><Param>Value</Param><Value>Version</Value></PropertyEntry></Properties></DATA>
</ACTION>
```

`OPTIONS` as with SetVar (confirmed for `EvalVar` too, test 5.1, 09.12.2026: with 1 the existing variable kept its value). For `EvalVar` the Studio writes `</Properties></DATA>` on one line (for `Wait` and `Acl` on two); the generator knows both.

| `SOURCE` | Dialog source | `Param` names (alphabetical) | Result |
|---|---|---|---|
| `Registry` | „Registrierung“ | `Key`, `Registry` (plain text, e.g. `HKEY_CURRENT_USER`, `HKEY_LOCAL_MACHINE`), `Value` (value name) | registry value. 64-bit: `SetX64Mode` first. **Confirmed (test 5.1, 09.12.2026):** REG_SZ and REG_DWORD come as text (`42`); REG_EXPAND_SZ comes **unexpanded** (`%TEMP%\x`); a REG_MULTI_SZ with one entry gives that entry; REG_QWORD cannot be read (the variable is `???`, still `SUCCESS`). A missing value and a missing key both give `NOTFOUND` with `SUCCESS` |
| `IniFile` | „INI-Datei“ | `File`, `Param`, `Section` | parameter value |
| `SubString` | „Teilstring“ | `Length`, `Start`, `String` | substring (start counting 0/1 **open**) |
| `StringReplacement` | „Ersetzung in Zeichenkette“ | `Replace` (search term), `Replacement`, `String` | replaced text |
| `StringToken` | „Listenelement“ | `Delimiter`, `Index`, `String` | n-th element, **1-based, confirmed (test 1.1, 08.12.2026)**: `a;b;c` → index 1 = `a`, index 3 = `c`. Index 0 returns an empty value and still `SUCCESS`. Index beyond the last element: **open** |
| `InstalledSoftwareInfo` | „Installierte Software Infos“ | `Name` (display name; wildcards → list) | `FOUND`/`NOTFOUND` + child variables. **Follows the x64 mode**, see „Installed software lookup“ below |
| `Expression` | „Berechneter Ausdruck“ | `Expression` | result of a single-line VBScript expression; syntax, operators, functions, error value and checks: **`expressions.md`** |
| `FileInfo` | „Datei- und Verzeichnisinformationen“ | `FileTimes` (1 = read timestamps), `Name` | `FOUND`/`NOTFOUND` + child variables. A missing file is `NOTFOUND` with `SUCCESS`, not an error (confirmed, test 4.1, 09.12.2026). **Confirmed (test 5.1, 09.12.2026):** a folder is `FOUND` only **without** a backslash at the end (`C:\Data\` is `NOTFOUND`). Children seen: `.Name` = full path (file and folder), `.Path` = folder of a file, `.Size` = bytes of a file. Not set for a text file or a folder: `.Attributes`, `.Type`, `.Version`, `.FileVersion` (a child that does not exist stays as literal text). Further children for programs: **open** |
| `ProcessInfo` | „Prozessinformationen“ | `Name` (name or PID, wildcards → array) | `FOUND`/`NOTFOUND` + `.Account .CPU .CommandLine .Created .Filename .PID .WorkingSetSize` |
| `XML` | „XML“ | `Attribute`, `Default`, `Name` (file), `Path` (XML path) | attribute value or `Default` |
| `TextFile` | „Textdatei“ | `Index` (line; empty = `<Value/>` = whole file), `Name` | line content (whole file with empty index confirmed in Internet-Speedtest.bds; the value then includes the line break at the end of the file, test 5.1, 09.12.2026: compare with `STARTSWITH` or `CONTAINS`, or read line 1). Missing file → `NOTFOUND` (test 1.7, 08.12.2026) |
| `bImageFile` | (not in the help) | `Name` (e.g. `.iso`) | **open** – probably info about an image file |

## Installed software lookup (`InstalledSoftwareInfo`)

**Confirmed (tests 4.1 and 4.2, 09.12.2026):**

- `Name` is the display name as listed under installed apps. The variable becomes `FOUND` or `NOTFOUND`. A product that is not there gives `NOTFOUND` with `SUCCESS`, not an error.
- **The lookup follows the x64 mode.** Without x64 mode it sees only 32-bit products (a 64-bit product is `NOTFOUND`). Between `SetX64Mode on` and `off` it sees only 64-bit products (a 32-bit product is `NOTFOUND`). To learn whether a product is installed, look in both lists: first without x64 mode and, if that is `NOTFOUND`, once more in x64 mode. The recipes do this in the subroutine `FindApp` (`recipes.md`); `bds_tool.py check` notes a script that looks in one list only.
- **Child variables** after a hit: `{App.DisplayName}`, `{App.DisplayVersion}`, `{App.Publisher}`, `{App.UninstallString}`. These four are all that is known. Other values of the product's uninstall key are **not** available, even when the product has them: `{App.InstallLocation}`, `{App.InstallDate}`, `{App.EstimatedSize}`, `{App.VersionMajor}`, `{App.InstallSource}`, `{App.URLInfoAbout}`, and also `{App.Name}` and `{App.Version}` stay as literal text. Need one of those? Read it from the registry (`EvalVar` `Registry`) or with PowerShell.
- **Wildcards** (`Microsoft*`): the variable is still `FOUND`, `{App.COUNT}` is the number of hits, and each hit has its own children: `{App.1.DisplayName}`, `{App.1.DisplayVersion}`, `{App.1.UninstallString}`. The children without an index (`{App.UninstallString}`) are filled as well, with the first hit. `{App.1}` alone is not a variable. After a lookup with an exact name there is no `{App.COUNT}` and no `{App.1.…}`: with an exact name use the children without index, with wildcards check `{App.COUNT}` before you act on "the" product.
- **Hidden entries are found too:** an entry that Windows does not show in its list of apps (`SystemComponent` = 1, e.g. a runtime) is `FOUND` like any other. `FOUND` therefore does not mean "the user sees it under installed apps".
- The uninstall string comes exactly as the product registered it: possibly with `%windir%` not expanded, with quotes, with a product code in braces (bDS leaves a GUID in braces alone). Run it through `cmd.exe /c "…"` (`system-functions.md`), and for a 64-bit product in x64 mode, so that `%windir%\system32` and `%ProgramFiles%` mean the 64-bit folders.
- Comparing versions: `{App.DisplayVersion}` in a `Conditional` with the option `version` works (`{App.DisplayVersion} >= 0.0` and `< 9999.0` were both true for 26.1.161.0; `program-flow.md`). Use the PowerShell check of the recipe `msi-update` when several entries can match and the highest version counts.

**Note on variable syntax:** in embedded scripts baramundi replaces `{Var}` but **not** `@Var@` (run test 08.12.2026). Expressions also use `{Var}`: `{Number}+1` with Number = 7 gave 8 (confirmed). Text variables go in quotes inside an expression: `UCase("{Name}")` (`expressions.md`).
