# Job parameters („Konfigurierbare Parameter“ / "Configurable parameters")

> **Status: 09.12.2026.** Source marking as in `base-structure.md`. **Confirmed** = Studio test 5.2 (09.12.2026, run as a job on a Windows client and with F5 in the Studio, 2026 R1). **Help** = baramundi documentation „Konfigurierbare Parameter“ (2026 R1, German and English). Open points at the end.

A job parameter is a value that the person who creates a job types in, so one script serves many jobs without being edited. The baramundi help calls it „Konfigurierbarer Parameter“ at the application and JobParameter in scripts.

## How it works

1. **In the script:** read the value as `{JobParam.Name}`, anywhere a variable is replaced. **Confirmed (test 5.2):** in a `SetVar` value, directly in another action's field, in a condition and inside embedded PowerShell; umlauts arrive unchanged. Prefix and name are case-insensitive (`{jobparam.name}` gave the same value).
2. **At the application, not in the `.bds`:** the script is added to the Management Center as an application. Its properties have the tab „Konfigurierbare Parameter“ (English: "Configurable parameters") with two tables:
   - „Parameter“: columns Name, Type („Typ“), Data („Daten“), Default value („Standardwert“).
   - „Passwort Parameter“ ("Password parameter"): columns Name, Default value.
3. **In the job:** when a job step for the application is created, the dialog „Jobschritt erstellen/bearbeiten“ ("Create/Edit job step") shows one line per parameter (English page title "Installation parameters"). The default value is filled in already (confirmed); a password is shown as dots.
4. **At run time** the agent replaces `{JobParam.Name}` with the value of that job.

**Not in server-side actions:** SSA jobs have no job parameters (`server-side.md`); use variables of the device or its logical group there.

A `.bds` file therefore cannot define a job parameter. The skill writes the script and **tells the user which parameters to create at the application**: name, type, required or optional, meaning, example value.

## Types (column „Typ“)

| Type (English UI) | At run time |
|---|---|
| String („Zeichenkette“) | the text. Help: text without single and double quotation marks |
| Number | a whole number (help). **Confirmed:** `90` arrives as `90`; conditions compare it as a number (`90 > 50` and `90 < 100` are both true, which a text comparison would not give) |
| On/Off field | `T` (set) or `F` (not set) (help) |
| Drop down list | one value of a fixed list; the values go into the column „Daten“ ("Data"), separated by `|` (help) |
| Editable drop down box | free text with a selection list (help) |
| Folder name, File name | free text field with a selection dialog (help) |
| Date | a date (help); the format that arrives is **open** |
| Certificate | offered in the list (seen in 2026 R1); not described in the help, **open** |

„Daten“ ("Data") is described as "value of the parameter"; in practice it holds the value list of a drop down list. „Standardwert“ is the value a new job starts with.

## What arrives in special cases (confirmed, test 5.2)

| Case | `{JobParam.Name}` becomes |
|---|---|
| value typed in the job | the value |
| left empty in the job | empty text |
| default value, not changed in the job | the default value |
| **not created** at the application | stays literal: the text `{JobParam.Name}` (like any unknown variable) |
| password parameter | the password **as plain text**, read with the same `{JobParam.Name}` |
| **F5 in the Studio** (no job) | every `{JobParam.…}` stays literal, also one with a default value and in embedded PowerShell |

**Caution, confirmed under F5:** the literal text `{JobParam.T52Zahl}` passed both `> 50` and `< 100`. A range check alone does not catch a missing value: always test `CONTAINS JobParam.` first.

## One pool per job (help)

All job parameters of a job are sent to the device together at job start. If two steps of the same job use the same parameter name, the value of the **last step overwrites** the earlier ones. So give parameters a name that belongs to the script (`EdgeHomepageUrl`, not `Url`).

## Rules for the skill

- **Ask in the interview** who sets each value: fixed in the script (SETUP variable), or per job (job parameter), and which type fits (a choice from a few values → Drop down list or On/Off field; a number → Number).
- **Take it over once, in SETUP:** `SetVar HomepageUrl = {JobParam.EdgeHomepageUrl}`, then use `{HomepageUrl}` everywhere else. The script names its inputs in one place (standards, rule 3).
- **Check a required value** in CHECK, before the first action that uses it. Both conditions are confirmed by test 5.2:

```
Conditional {HomepageUrl} CONTAINS JobParam.
    EndBDS
      RETURNMESSAGE: Job parameter EdgeHomepageUrl is not created at the application (tab Configurable parameters). Nothing was changed.
      RETURNMODESTR: error
Conditional {HomepageUrl}x = x
    EndBDS
      RETURNMESSAGE: Job parameter EdgeHomepageUrl is empty: enter a value when creating the job. Nothing was changed.
      RETURNMODESTR: error
```

  The first catches a parameter that was never created (the variable then holds the literal name), the second an empty one. Write the messages in English, like every script text. Then check the form the script needs (number range, path, URL) like any other input.
- **Optional with a default:** prefer a default value at the application (it fills every new job). If the script needs its own fallback, set it after the takeover only for the two cases above: `SetVar Days = 90` with `condition: {Days} CONTAINS JobParam.`, and a second one with `condition: {Days}x = x`.
- **Password parameters arrive as plain text.** Switch logging off (`logging_enabled: 0`) for every step that uses the value, the `SetVar` takeover included; never write it to a file, a log or a job message. Give the SETUP variable a name the checker recognises as a secret (containing `Password`, `Kennwort`, `Secret`, `Token` …).
- **In PowerShell** take a free-text value over in a here-string (`@'` … `'@`, `system-functions.md`). A String parameter has no quotation marks by the help, so `'{JobParam.Name}'` is also safe for it; Folder name, File name and Editable drop down box are free text and may contain an apostrophe.
- **Hand-over:** `bds_tool.py summary` lists the job parameters a script reads. Put them into a table for the user: name, type, required or optional, default value, meaning, example value, and the sentence that they are created on the tab „Konfigurierbare Parameter“ of the application.
- **Testing:** a job parameter gets its value from a job. Under F5 in the Studio it stays literal (confirmed, test 5.2), so the CHECK above ends the run. Tell the user to test such a script as a job, or, for a debug run, to put a temporary `SetVar` with a test value right after the takeover in SETUP and remove it before saving the final version.

## Open

- The format of a Date parameter; what the type Certificate delivers.
- The help says that configurable parameters are "set globally"; what that limits in practice is not clear.
