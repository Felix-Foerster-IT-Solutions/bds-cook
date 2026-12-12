# Section: User interaction („Benutzerinteraktion“)

Building blocks: **Show message** („Nachricht anzeigen“, `ShowMsg`) and **User input** („Benutzereingabe“, `UserInput`).
Source: Felix Förster // IT Solutions' export `Benutzerinteraktion.bds`, baramundi 2026 R1. Base structure and common ACTION attributes see `base-structure.md`.

Legend: **confirmed** = unambiguous from export, **assumption** = plausible, still to be confirmed by Felix Förster // IT Solutions.

---

## ShowMsg (Show message)

Shows a message on the client as text, HTML, web page (URL) or file. Per help also intended for corporate-design customisation of software distribution.

```xml
<ACTION type="ShowMsg" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
<FORMAT>0</FORMAT>
<CONTENT>This is a text message.</CONTENT>
<OPTIONS>33</OPTIONS>
<TIMEOUT>60</TIMEOUT>
</DATA>
</ACTION>
```

| Field | Required | Values | Meaning |
|---|---|---|---|
| `FORMAT` | yes | 0 / 1 / 2 / 3 | 0 = text, 1 = HTML, 2 = URL, 3 = file (path to a file that is displayed; per help) |
| `CONTENT` | yes | string | Text; HTML XML-escaped (`&lt;html&gt;…`); URL without scheme possible (`www.youtube.com`); for file: path (see note) |
| `OPTIONS` | yes | bitmask (integer) | display options, see below |
| `TIMEOUT` | yes | seconds, **min. 10** | display duration (only effective with OPTIONS bit 1) |

### OPTIONS bitmask (confirmed, single-bit test 08.12.2026)

Dialog fields: type, content, **use timeout** („Timeout verwenden“), duration, **influence** („Einfluss“), **keep window in foreground** („Fenster im Vordergrund halten“), **continue script immediately** („Skriptausführung sofort fortsetzen“).

| Bit | Meaning |
|---|---|
| 1 | use timeout |
| 2, 4, 8 | influence (only visible with bit 1, see below) |
| 16 | continue script immediately |
| 32 | keep window in foreground |

| Influence bits | Dropdown „Einfluss“ |
|---|---|
| 0 | user cannot change timeout |
| 6 (2+4) | user can change timeout |
| 14 (2+4+8) | user can disable timeout |

Do not use other combinations of 2/4/8. Without bit 1 the timeout area is greyed out (duration shows 0).

**Formula:** `OPTIONS = timeout(1) + influence(0|6|14) + continueImmediately(16) + foreground(32)`

Examples: 33 = timeout, no change, foreground · 39 = timeout, change, foreground · 63 = timeout, disable, continue immediately, foreground · 15 = timeout, disable · 32 = foreground only, no timeout · 0 = nothing.

### File (FORMAT 3)

Per help, type "file" is a **path** to a file that is displayed („Durchsuchen“ sets the path). „Importieren“ instead loads the *content* of a file into the field. In Felix Förster // IT Solutions' first export FORMAT 3 contained the start of a PNG, probably loaded via „Importieren“ and truncated at the first null byte. **Rule:** with FORMAT 3 always put a path into `CONTENT`, never binary data.

### Meaning of the options (help)

- Influence "change": user can extend or cancel the display duration. "no change": no influence. "disable": user can switch off the timeout.
- Keep window in foreground: window cannot be covered.
- Continue script immediately: script does not wait for the display to end.

---

## UserInput (User input)

Builds a prompt dialog with up to 5 buttons, icon and timeout; the chosen button goes into the return variable.

Per help:
- **Variables** are allowed in title, text and buttons.
- If a variable used as button text is empty at runtime, the button is **not shown**. This allows dynamic dialogs.
- Without its own name the return variable is automatically called **`UserInput`**.

Note: in the export all child elements of `DATA` follow each other without line breaks. Probably irrelevant for import; keep the form when modifying existing scripts.

```xml
<ACTION type="UserInput" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
<USERINPUTCAPTION>Restart required</USERINPUTCAPTION><USERINPUTTEXT>Restart now?</USERINPUTTEXT><VARNAME>ExitCode</VARNAME><USERINPUTBUTTONS><USERINPUTBUTTONTEXT>Now</USERINPUTBUTTONTEXT><USERINPUTBUTTONTEXT>Later</USERINPUTBUTTONTEXT></USERINPUTBUTTONS><USERINPUTDEFAULTCHOICE>10000</USERINPUTDEFAULTCHOICE><USERINPUTUSETIMEOUT>true</USERINPUTUSETIMEOUT><USERINPUTTIMEOUT>60</USERINPUTTIMEOUT><USERINPUTICON>32</USERINPUTICON></DATA>
</ACTION>
```

| Field | Required | Values | Meaning |
|---|---|---|---|
| `USERINPUTCAPTION` | yes | string | window title |
| `USERINPUTTEXT` | yes | string | message text |
| `VARNAME` | yes | variable name | return variable. Empty = `UserInput` (help). In Felix Förster // IT Solutions' examples `ExitCode` |
| `USERINPUTBUTTONS` | yes | 1–5 × `USERINPUTBUTTONTEXT` | button labels, in order (max. 5 per example, assumption) |
| `USERINPUTDEFAULTCHOICE` | yes | number | dialog field „Standardauswahl“ (default choice), see below |
| `USERINPUTUSETIMEOUT` | yes | `true` / `false` | timeout active (lower case!) |
| `USERINPUTTIMEOUT` | yes | seconds, **a number from 1 to 65535** | time limit; written even with `false`. **No variable:** with `{Seconds}` the dialog shows 0 and refuses to close („Der Timeoutwert befindet sich außerhalb des Wertebereichs [1, 65535]“) (confirmed, test 5.1, 09.12.2026) |
| `USERINPUTICON` | yes | 16 / 32 / 48 / 64 | dialog field „Icontyp“. Confirmed: 16 = error, 32 = question, 48 = warning, 64 = information |

Dialog „Benutzereingabe“: title, text, return variable, buttons 1–5, icon type, default choice, „Timeout aktivieren“ (checkbox), timeout duration, button „Vorschau“ (preview).
**Default choice (confirmed, test 08.12.2026):** `USERINPUTDEFAULTCHOICE = 10000 + (n − 1)` for button n, i.e. 10000 = button 1 … 10004 = button 5. Probably the button that applies when the timeout expires.
Values outside (0, 1, 2, 3, −1 tested) are shown by the editor as „Abbrechen“ (cancel) (confirmed by Felix Förster // IT Solutions); the preview then focuses button 1. **Confirmed:** "cancel" = `2`. Invalid values (tested 3, −1) were written back as 2 after Felix Förster // IT Solutions re-exported without changing them: the Studio rewrites them itself (probably when opening the dialog and confirming with OK, or when saving). The skill only writes 2 or 10000–10004.
Preview: the window title shows the countdown ("<title> - 59 s").

In the script overview the steps appear as „Anzeige einer Nachricht: <content>“ and „Benutzereingabe [<title>] abfragen“. Line breaks in content are shown as "§" in the overview.

**Result (confirmed by run 08.12.2026):** `{VARNAME}` = number of the chosen button, **1-based** (button "first" → 1). Additionally child variable `{VARNAME.SelectedText}` = label of the button. **Timeout and cancel (confirmed (test 1.1, 08.12.2026)):**
- Timeout with default choice `2` („Abbrechen“): `{VARNAME}` = `CANCEL`, `{VARNAME.TimedOut}` = `YES`, no `.SelectedText` (stays literal `{VARNAME.SelectedText}`).
- Timeout with default `10001` (button 2): `{VARNAME}` = `2`, `.SelectedText` = label of button 2, `.TimedOut` = `YES`. So the default choice is the button that applies on timeout.
- Timeout with default `10000` (button 1), one button, timeout 1 second: `{VARNAME}` = `1`, `SUCCESS` (confirmed, test 5.1, 09.12.2026).
- Window closed with the X (no timeout active): `{VARNAME}` = `CANCEL`, neither `.SelectedText` nor `.TimedOut` exists.
- In all three cases `{BDScript.LastResult}` = `SUCCESS`: cancel is not an error. Check `{VARNAME}` = `CANCEL` explicitly.
- Whether `.TimedOut` exists after a normal click (e.g. `NO`): **open**. Do not rely on `.SelectedText` or `.TimedOut` without the case above; test `{VARNAME}` first.
Example condition: `<CONDITION op1="{Choice}" op="=" op2="1" options="1"/>`.

---

## Review rules

- FORMAT only 0–3; with 3 `CONTENT` must be a file path, no binary data.
- ShowMsg `TIMEOUT` at least 10 if timeout is active.
- HTML content must be XML-escaped.
- UserInput: at least 1, at most 5 buttons.
- `USERINPUTUSETIMEOUT` only `true`/`false`.
- `USERINPUTTIMEOUT` only a number from 1 to 65535, never a variable. ⚙
- `USERINPUTICON` only 16/32/48/64.
- `USERINPUTDEFAULTCHOICE` only 2 (cancel) or 10000–10004, and must point to an existing button.
- ShowMsg `OPTIONS`: influence part only 0, 6 or 14; influence without bit 1 has no effect.
- Umlauts: file must be ISO-8859-1.
