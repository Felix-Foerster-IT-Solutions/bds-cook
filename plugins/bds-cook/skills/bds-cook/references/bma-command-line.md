# bMA command line (`BMACmd.exe`)

> **Status:** from the baramundi help („bMA Command Line Interface“, 2026 R1). Run in test 4.2, 09.12.2026: the program's place, `IsDoNotDisturbActive`, `Log`, `SetCustomVar` and an unknown command, each with its exit code. Not run: `Control`, `OpenKiosk`, `RestartJob`, switching „Nicht stören“. Test 4.3 (09.12.2026): `SetCustomVar` on an existing string variable, value checked in the bMC. Read this file when a script has to talk to the agent or the server: set a custom client variable, write to the server log, restart a job, open the kiosk, switch „Nicht stören“.

`BMACmd.exe` is a small program that passes an instruction to the baramundi Management Agent (bMA) on the same device. It needs no installation, no further DLL and no elevated rights, and it can be started from a UNC path. A deploy script calls it with `LaunchProcess`.

## Where it is

It lies in the agent folder: `{BMAPath}\BMACmd.exe`. **Confirmed (test 4.2, 09.12.2026):** `{BMAPath}` was `C:\Program Files (x86)\baramundi\BMA` (no trailing backslash) and `BMACmd.exe` was there. Still check the file first (`EvalVar` `FileInfo`) so that a missing agent gives a clear message.

## Syntax

```
BMACmd.exe /Cmd:<Command> <options of the command>
```

A parameter value with spaces goes in double quotes: `/Text:"Driver update done"`. Optional parts are shown in `[ ]`.

| Command | Call | Effect |
|---|---|---|
| `Control` | `/Cmd:Control /Code:Connect` · `/Code:Disconnect` | agent connects to the server / drops the connection |
| `IsDoNotDisturbActive` | `/Cmd:IsDoNotDisturbActive` | return code 1 = „Nicht stören“ is on, 0 = off |
| `ToggleDoNotDisturb` | `/Cmd:ToggleDoNotDisturb` | switches between on and off |
| `DoNotDisturbOn` / `DoNotDisturbOff` | `/Cmd:DoNotDisturbOn` | switches the mode on / off |
| `Log` | `/Cmd:Log [/Type:<n>] /Text:<text>` | writes an entry to the **server** log. `Type` 1 = information (default), 2 = warning, 4 = error |
| `OpenKiosk` | `/Cmd:OpenKiosk` | asks for the kiosk in device mode; return codes below |
| `RestartJob` | `/Cmd:RestartJob /Job:<job name>` | starts a job on this client again. Only a job that is already assigned to the client |
| `SetCustomVar` | `/Cmd:SetCustomVar /Category:<category> /Name:<name> /Value:<value>` | sets a custom variable of the client |

Notes from the help:

- **„Nicht stören“** must be allowed first in the bMC: „Konfiguration > Server > Management Agent > Nicht stören > Nicht stören erlaubt“. Windows Server and Windows XP do not support the mode.
- **`SetCustomVar`:** the variable has to be created in the bMC (node „Konfiguration“) for the value to arrive there. Category and name must match the definition. **Confirmed (test 4.3, 09.12.2026):** for an existing variable of type string the value arrived and was visible in the bMC after the run; the old value is overwritten. **Exit code 0 is no proof (test 4.2, 09.12.2026):** a call with a category and name that were most likely not defined returned 0 as well. The exit code only says that BMACmd handed the instruction over, so a typo in category or name goes unnoticed. Other variable types than string: not run.
- **Exit codes seen (test 4.2, 09.12.2026):** `IsDoNotDisturbActive` 0 (mode off), `Log` 0, `SetCustomVar` 0, an unknown command 1.
- **`OpenKiosk` return codes:** 0 ok · 1 communication error between bMA and BMACmd · 2 bMA not reachable · 3 server not reachable · 4 BMACmd does not run in the main session · 5 not allowed (bMA in Internet mode) · 6 internal error on the server.
- For Android Enterprise dedicated devices the help names two more arguments, `/ActivateDDFullAccess=<endpoint name or id>` and `/DeactivateDDFullAccess=<…>` (remote full access; activating asks for a password). Out of scope for this skill.
- Further reading named by the help: KB14601 (OpenKiosk with sample script), KB14709 (read BIOS version with BMACmd), KB14708 (read device data such as the WUA version).

## In a deploy script

Set a client variable (complete flow: recipe `client-variable`, see `recipes.md`):

```
SetVar BmaCmd = {BMAPath}\BMACmd.exe
LaunchProcess
  COMMAND: {BmaCmd}
  PARAM: /Cmd:SetCustomVar /Category:"{VarCategory}" /Name:"{VarName}" /Value:"{VarValue}"
  RETURNCODES: 0
  VARNAME: ExitCode
  ignore_error: 1
Conditional {BDScript.LastResult} = FAILED
    EndBDS
      RETURNMESSAGE: Client variable was not passed on: BMACmd exit code {ExitCode}
      RETURNMODESTR: error
```

A line in the server log:

```
LaunchProcess
  COMMAND: {BMAPath}\BMACmd.exe
  PARAM: /Cmd:Log /Type:2 /Text:"{Client}: disk space below 10 GB"
  RETURNCODES: 0
```

Read the „Nicht stören“ state: the answer is the return code, so accept both codes and take it from the variable.

```
LaunchProcess
  COMMAND: {BMAPath}\BMACmd.exe
  PARAM: /Cmd:IsDoNotDisturbActive
  RETURNCODES: 0;1
  VARNAME: DoNotDisturb
```

Rules:

- The client cannot read a custom variable back with BMACmd, and exit code 0 does not prove that the value arrived. Word the result message accordingly ("handed to the agent", not "set") and tell the user in the hand-over to check the value in the bMC.
- Never pass secrets: the value is part of a command line and of the job log.
- `RestartJob` from inside a job can loop (the job restarts itself). Only with a condition that ends it, and name the risk in the review.
- `Log` writes to the server log, not to a file on the client. For a client-side log file use the recipe `log-file`.
