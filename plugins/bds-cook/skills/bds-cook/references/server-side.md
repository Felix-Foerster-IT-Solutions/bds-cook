# Server-side actions (job step „Serverseitige Aktion ausführen“)

Source: baramundi help, 2026 R2, pages on the job step „Serverseitige Aktion ausführen“ (supplied as PDF, 12.12.2026). Status **help**, except where marked **confirmed (test 8.1, 12.12.2026**, job with one SSA step, bServer context, on 2026 R2). Read this file when a script is meant to run as a server-side action (SSA), or when the user mentions the folder `Serverside`, bConnect from the server, or devices without an agent.

## What it is

- A job step that runs a deploy script **on the bMS server on behalf of a target device**. Typical use: talk to infrastructure (AD, bConnect, a network device, a Linux or mobile device without a Windows agent).
- The `.bds` must lie **directly** in `\\<server>\bms$\Scripts\Serverside`. Subfolders are not supported: a script in a subfolder makes the job fail. The job step takes the file name only (relative).
- The step starts **even when the target is not reachable**; the script itself must cope with that.
- Variables of the target device are provided (file `vars.xml`, see below); the extra bMS variables of server-side actions are listed in `bms-variables.md`, section "Server-side actions".

## Confirmed at run time (test 8.1, bServer context)

- Account **LocalSystem** (`nt authority\system`, `S-1-5-18`, admin token), session 0. `{%TEMP%}` = `C:\Windows\TEMP`.
- The deploy script runs as a **32-bit process**, as on a client: embedded PowerShell was Windows PowerShell 5.1 in 32 bit. Use `SetX64Mode` for 64-bit registry, `System32` or 64-bit PowerShell.
- **Relative paths differ by action:** a `CreateFile` with a relative name landed in the temporary folder `%ProgramData%\baramundi\ServerSideExecution\BDSExecution\<GUID>\`, as the help says. Embedded PowerShell does **not** start there: its working folder was `C:\Windows\SysWOW64\WindowsPowerShell\v1.0`. Inside an embedded script always use absolute paths (or pass the folder in from a variable).
- `{Server}` = the server's computer name; `{Client}` and `{Machine}` = the **target device**; `{Job.Name}`, `{DIP}`, `{BMSPath}` are filled.
- **No job parameters** in SSA jobs (confirmed by a user's server, 12.12.2026): `{JobParam.…}` cannot be used. Settings and secrets come from variables of the device or its logical group, e.g. `{Group.bMS.<name>}`.
- **A variable that is not defined stays literal**, also `{Group.bMS.<name>}` (test 8.1, V3). A check `{Group.bMS.X}` = empty only catches a variable that exists with an empty value; also check `{Group.bMS.X}` contains `Group.bMS.` (literal = not defined for this device).
- The installation account of the target may lack write rights on the server (no write access to `C:\ProgramData` in test 8.1, run B): write files to a folder the chosen security context can write.

## Settings of the job step

| Setting | Meaning |
|---|---|
| „baramundi Deploy-Skript“ | file name inside `Serverside` |
| „Sicherheitskontext“: „Konfigurierter Installationsbenutzer“ | runs with the installation account configured for the **target device**; must be able to authenticate on the server; UAC can get in the way |
| „Sicherheitskontext“: „bServer Kontext (LocalSystem oder Dienstebenutzer)“ | runs as the account of the bServer service; the only way to start administrative processes on the server without UAC; network access may be limited |
| „Skriptabbruch nach x Minuten“ | hard time limit; the script is ended after it. Later job steps still run if the step's error handling is "ignore error and continue" |

## Rules for writing an SSA script

1. **No dialogs.** Nobody sits at the server: no `ShowMsg`, no `UserInput`, no `KeyboardMouseLock`, no GUI automation. Report through `EndBDS` messages and a log file.
2. **Paths are the server's.** `C:\…`, `{%TEMP%}`, registry and services refer to the bMS server, not to the target device. Reach the device only over the network (share, remote command, API).
3. **Working folder is temporary.** At run time the script is copied into its own folder below `%ProgramData%\baramundi\ServerSideExecution`, together with `vars.xml`; the folder is deleted when the step ends. Relative paths = throw-away helper files; absolute paths for anything that must stay.
4. **`IncludeBDS` with an absolute path** (UNC or local), never relative, even if the included file lies in `Serverside` too.
5. **Only for scripts that contact the device itself** (network, SSH, a device without agent), not for scripts that only talk to the server or bConnect. **Retry instead of failing when the target is offline:** `EndBDS` with mode „Beenden mit Erfolg“ (`RETURNMODESTR` 1) and `#DELAYJOB#` somewhere in `RETURNMESSAGE` reschedules the job after the interval set in Configuration > Server > Job execution (tab General). Danger: without a limit the job is rescheduled forever. Check at the start whether a retry still makes sense (for example a counter in a file, or a date), and end with an error after N attempts.
6. **No credentials in the script.** Every domain user can read the script folder by default, and the share `bms$` is created with Full Control for Everyone. Ask the admin to restrict the rights; take secrets from a variable of the device or its logical group (SSA jobs have no job parameters) and switch logging off for steps that use them.
7. **Keep it short.** At most 25 server-side actions run at the same time; further jobs wait. A server shutdown kills running SSAs with all child processes; waiting ones run after the restart.

## Behaviour in jobs

- SSA steps can be mixed with client steps. SSA steps at the start of a job with user interaction run **before** the user sees the dialog. A job with only SSA steps shows nothing on the client.
- If the user postpones the job, the SSA steps wait too. If the user declines, SSA steps that already ran stay done. At shutdown the device does not wait for SSA steps at the end of the job.
- Cancelling a job informs the agent only if the job has client or boot client steps.
- Status of running and waiting SSAs: server status, module „Server Side Action Executor“ (node „Modulzustände“).

## Logging

The run is logged into the bServer log in `%ProgramData%\baramundi\logs` after the key `bDSRunLogLevel` is set in `bserver.exe.config` (the file lists the levels). For your own trace, write a log file with an absolute path.

## Review points

The review points are in `review-checklist.md`, section Environment. `check` applies them when the script properties say "server-side", when an `EndBDS` contains `#DELAYJOB#`, or with `check --ssa`.
