# Section: File operations („Dateioperationen“)

> **Status:** XML structure **confirmed** by Felix Förster // IT Solutions' export `examples/Gesamt.bds` (08.12.2026, 2026 R1). Meanings from the baramundi help. Numeric values of bitmasks and selection lists are, where marked, **assumption** until tested. Common attributes, conditions and variable syntax see `base-structure.md`.

Paths from the client's point of view. `{DIP}` and other variables allowed. Several file patterns separated by `;`.

| Action | `type` | Elements in `DATA` |
|---|---|---|
| Copy files | `CopyFiles` | `SOURCE` (folder), `DESTINATION`, `FILES` (pattern, e.g. `*` or `*.bmp;*.png`), `OPTIONS`. **Confirmed (test 1.7, 08.12.2026):** `*.txt` copied only `.txt`; a missing destination folder is created |
| Delete files | `DeleteFiles` | `NAME` (path with wildcards). **Confirmed (test 5.1, 09.12.2026):** `folder\*.txt` deletes only in that folder, files in subfolders stay; a file that does not exist gives `SUCCESS` |
| Move files and folders | `MoveFileOrFolder` | `SOURCE`, `DESTINATION`, no options (dialog „Datei/Verzeichnis verschieben“: only „Quelle“ and „Ziel“). File move with rename confirmed (test 1.7, 08.12.2026); what happens when the target exists: section "MoveFileOrFolder and existing targets" |
| Create folder | `CreateFolder` | `NAME`, `OPTIONS` (0 observed, meaning **open**). On a folder that already exists the action returns `SUCCESS` (confirmed, test 4.1, 09.12.2026) |
| Delete folder | `DeleteFolder` | `NAME`. **Confirmed (test 5.1, 09.12.2026):** deletes the folder with everything in it (files and subfolders); a folder that does not exist gives `SUCCESS` |
| Create shortcut | `CreateShortcut` | see below |
| Delete shortcut | `DeleteShortcut` | `NAME`, `USERTYPE`, `LOCATIONTYPE` |
| Variable replacement in file („Variablenersetzung in Datei“) | `CopyFileReplaceVars` | `SOURCE`, `DESTINATION` (must not be equal). **Confirmed (test 1.7, 08.12.2026):** replaces script variables and bMS variables (`{Client}`) in the copy |
| Create file (not in the help) | `CreateFile` | `FILENAME`, `ENCODING`, `CONTENT` (multi-line, variables allowed), `OPTIONS`; values see below. A missing folder in the path is created (confirmed, test 4.1, 09.12.2026) |
| Download file | `DownloadFile` | `URL`, `FILENAME`, `OPTIONS` (1 = overwrite, assumption). HTTPS download confirmed (test 1.7, 08.12.2026) |
| Extract archive | `Unzip` | `FILENAME` (archive), `TARGET`, `OPTIONS` (0, **open**). ZIP extract with `OPTIONS` 0 into a new folder confirmed (test 1.7, 08.12.2026). **Confirmed (test 5.1, 09.12.2026):** existing files in the target are overwritten without a question; a missing target folder is created, also several levels deep; a missing archive gives `FAILED` |
| Set value in INI file | `SetIniValue` | `INIFILE`, `SECTION`, `INIVALUENAME`, `VALUE` (creates a missing INI file, confirmed (test 1.7, 08.12.2026)) |

## CreateFile values (confirmed (test 1.1, 08.12.2026))
- `OPTIONS` 0 = do not overwrite: if the file exists, the action fails („Die Datei … existiert bereits und die Überschreiben-Option ist nicht aktiviert“) and the file keeps its old content.
- `OPTIONS` 1 = overwrite.
- `OPTIONS` 2 = append. No line break is added between old and new content (`erste` + `zweite` → `erstezweite`); start `CONTENT` with a line break if you need one. Creates the file if missing.
- `ENCODING` 0 = ANSI / Windows-1252 (`äöü` → bytes `E4 F6 FC`). `ENCODING` 1 = UTF-8 **with BOM** (`EF BB BF` + `C3 A4 C3 B6 C3 BC`).
- In the overview the step reads „Text in Datei [<path>] schreiben“.

## CopyFiles OPTIONS (bitmask)
Dialog „Datei(en) kopieren“ (screenshot 12.12.2026), fields „Quellverzeichnis“, „Zielverzeichnis“, „Dateien“ (default `*`), box „Optionen“: left „Existierende Dateien überschreiben“, below it indented „Schreibgeschützte Dateien überschreiben“ and „Nur neuere Dateien kopieren“; right „Gesperrte Files beim nächsten Reboot überschreiben“, „Verzeichnisse mit allen Unterverzeichnissen kopieren“, „Backups von überschriebenen Dateien erstellen“, „NTFS-Berechtigungen kopieren“. A new action has the first two and „Gesperrte Files …“ ticked, which fits the observed value 11 = 1 + 2 + 8.
127 = all seven options on. **All bits confirmed (test 5.4, 12.12.2026: one action per bit opened in the dialog, plus F5 runs, 2026 R1):**

| Bit | Plan name | Dialog („Optionen“) | Behaviour (F5) |
|---|---|---|---|
| 1 | `overwrite` | „Existierende Dateien überschreiben“ | replaces an existing file (test 4.1). Without it an existing file stays and the action still returns `SUCCESS` |
| 2 | `overwrite-readonly` | „Schreibgeschützte Dateien überschreiben“ | with 1 + 2 a read-only target is replaced and is no longer read-only afterwards. With 1 alone the read-only target **keeps its old content and the action returns `SUCCESS`** |
| 4 | `keep-newer` | „Nur neuere Dateien kopieren“ | with 1 + 4 a target that is newer than the source stays; an older one is replaced. With 1 alone a newer target is overwritten |
| 8 | `replace-on-reboot` | „Gesperrte Files beim nächsten Reboot überschreiben“ | dialog only, behaviour not tested |
| 16 | `subfolders` | „Verzeichnisse mit allen Unterverzeichnissen kopieren“ | without 16 only the files directly in `SOURCE`; with 16 the subfolders too (test 5.1) |
| 32 | `backup` | „Backups von überschriebenen Dateien erstellen“ | an overwritten file is kept as `<name>.$bak1$` next to it (`k.txt.$bak1$`) |
| 64 | `ntfs-permissions` | „NTFS-Berechtigungen kopieren“ | dialog only, behaviour not tested |

Bits 2 and 4 belong to bit 1: in the dialog they are greyed out while „Existierende Dateien überschreiben“ is off, so set them only together with 1. A silent `SUCCESS` is possible twice (no bit 1, or a read-only target without bit 2): when the content matters, set 1 + 2 or verify afterwards.

`SOURCE`, `DESTINATION` and `FILES` accept variables.

```xml
<ACTION type="CopyFiles" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
<SOURCE>{DIP}\Vendor\Product</SOURCE>
<DESTINATION>C:\temp</DESTINATION>
<FILES>*</FILES>
<OPTIONS>17</OPTIONS>
</DATA>
</ACTION>
```

## MoveFileOrFolder and existing targets
**Confirmed (test 5.3, 12.12.2026, F5, 2026 R1):** the action returned `SUCCESS` in every case below, and the source was gone afterwards every time.
- File onto an existing file (`DESTINATION` = full file name): the target is **overwritten** without a question.
- File into a folder (`DESTINATION` = folder) that already holds a file of that name: overwritten.
- Wildcard (`SOURCE` = `folder\*.log`) into a folder: every match is moved, existing files of the same name are overwritten.
- Folder onto an existing folder of the same name (`src\F1` → `dst\F1`, `dst\F1` exists): the folder is moved **into** it (`dst\F1\F1`); the old files in `dst\F1` stay as they were. No merge, no replace.
- Folder into a parent that already holds a folder of that name (`src\F2` → `dst2`, `dst2\F2` exists): the contents are **merged**, files of the same name are overwritten by the source, nothing is nested.

So: to replace a folder, `DeleteFolder` the target first, or move into the parent folder and accept the merge. Never point `DESTINATION` at an existing folder of the same name and expect a replacement. Overwriting cannot be switched off: when an existing target must be kept, check for it first (`EvalVar` with `SOURCE: FileInfo` on the target, then a `Conditional` on its `FOUND` result, as the recipe `file-deploy` does) and skip the move.

## CreateShortcut
```xml
<ACTION type="CreateShortcut" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
<NAME>Label</NAME>
<FILENAME>C:\Program Files\App\app.exe</FILENAME>
<ARGEUMENT></ARGEUMENT>
<WORKINGDIR>C:\Program Files\App</WORKINGDIR>
<SYMBOL>%SystemRoot%\System32\SHELL32.dll:22</SYMBOL>
<DESCRIPTION>Description</DESCRIPTION>
<RELPATH></RELPATH>
<USERTYPE>0</USERTYPE>
<LOCATIONTYPE>1</LOCATIONTYPE>
<SHOWSTYLE>NORMAL</SHOWSTYLE>
</DATA>
</ACTION>
```

**Note:** the element really is called `ARGEUMENT` (typo by baramundi) – write it exactly like that.
`SYMBOL` = `file:index`. `SHOWSTYLE`: `NORMAL` observed (probably also `MINIMIZED`/`MAXIMIZED`, **open**).

`USERTYPE` (assumption, order of the help): 0 all users · 1 logged-on user · 2 default user. **Confirmed (test 1.7, 08.12.2026):** `USERTYPE` 0 + `LOCATIONTYPE` 0 → `C:\Users\Public\Desktop\<NAME>.lnk`; DeleteShortcut with the same values removes it. **Confirmed (test 5.1, 09.12.2026):** creating a shortcut that already exists replaces it (new target), `SUCCESS`.
`LOCATIONTYPE` (assumption): 0 desktop · 1 start menu · 2 programs · 3 autostart.
