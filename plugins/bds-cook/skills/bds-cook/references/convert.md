# Converting batch and PowerShell scripts to bDS

Used by `/bds-cook-convert`. Goal: a native bDS script following the standards that does what the source script does, where every step is visible in the Studio, logged by baramundi and has its own error handling. What bDS has no building block for stays embedded, in the smallest possible piece.

## Procedure

1. **Read the source completely** and write down what it does as a numbered list of effects (file copied, value set, program started), not as a list of commands. Note everything it takes from outside: arguments (`%1`, `param()`), environment variables, the folder it is started from, the account it expects.
2. **Map each effect** with the tables below. Look up the fields of the building block in its section file or with `bds_tool.py fields TYPE`. Decide per effect: native, or embedded (see "What stays embedded").
3. **Interview** on what the source leaves open (`interview.md`): the account the job runs as, 64-bit, what counts as success, what should happen when a step fails. A batch file usually ignores errors silently; ask whether that was intended instead of copying it.
4. **Plan and build** as in Create: start with `bds_tool.py new` (a recipe if the script is an installation), parameters into SETUP, the mapped actions into RUN, a VERIFY the source probably never had.
5. **Deliver** with a table "source line → action", the list of what stayed embedded and why, and every behaviour that differs from the source (for example: stops on the first error instead of running on).

Never run the source script to see what it does.

## Things that change meaning

| In the source | In bDS |
|---|---|
| `%~dp0`, `$PSScriptRoot`, relative paths | the files lie on the DIP: `{DIP}\<package folder>\…`. Ask where the package is stored |
| `%VAR%`, `$env:VAR` | `{%VAR%}` |
| own variables (`set X=…`, `$x = …`) | `SetVar` in SETUP, read as `{X}` |
| arguments `%1`, `param($x)` | SETUP variables; ask for the values the script was called with |
| `%ProgramFiles%`, `$env:ProgramFiles` | bDS runs as a 32-bit process: `{%ProgramFiles%}` gives `C:\Program Files (x86)`. Between `SetX64Mode on` and `off` it gives `C:\Program Files` (both confirmed). Read it into a SETUP variable inside an x64 block, or write the path out |
| `HKLM\SOFTWARE\…` written by a 64-bit script | registry actions between `SetX64Mode on` / `off` |
| `HKCU`, `%USERPROFILE%`, `%APPDATA%` | the job usually runs as System: these would hit the System account. Ask which user is meant |
| `%ERRORLEVEL%`, `$LASTEXITCODE` | `VARNAME` of the action, or `{BDScript.LastResult}` (`SUCCESS` / `FAILED`) |
| `exit /b N`, `exit N` | `EndBDS`: mode success, error, or return value with `RETURNCODESTR`, always with a message |
| runs on after an error (batch default) | a failing action ends the script. Keep "run on" only where the user wants it: `ignore_error: 1` plus a check |
| `pause`, `Read-Host`, `choice` | nobody sits at a job: remove, or `UserInput` if a logged-on user really has to decide |
| `echo` to the console | not visible in a job: drop it, or make it the `RETURNMESSAGE`, a `Comment`, or a log line |
| credentials in the script | never copy them into the bDS: leave the field empty for the Studio, switch logging off for the step, and tell the user the source contains a password |

## Batch (cmd) → building block

| Batch | bDS |
|---|---|
| `copy`, `xcopy`, `robocopy` | `CopyFiles` (folder + file pattern; subfolders and overwrite are options). `robocopy /MIR` also deletes: no single building block does that, keep it embedded or add `DeleteFolder` first and say so |
| `move`, `ren` | `MoveFileOrFolder` |
| `del`, `erase` | `DeleteFiles` |
| `md`, `mkdir` | `CreateFolder` |
| `rd /s /q`, `rmdir` | `DeleteFolder` |
| `echo text > file`, `>> file` | `CreateFile` (overwrite / append; append adds no line break by itself) |
| `if exist path` | `EvalVar` `FileInfo` → `Conditional` on `FOUND` / `NOTFOUND` |
| `if "%X%"=="y"`, `if %N% GTR 5` | `Conditional` |
| `set X=value` | `SetVar`; `set /a` → `EvalVar` `Expression` |
| `goto :label`, `:label` | `GotoLabel`, `Label` |
| `call :sub`, `:sub … goto :eof` | `CallSubroutine`, `Subroutine` |
| `call other.cmd` | convert it too and include its steps, or `LaunchProcess` `cmd.exe /c` if it must stay a file |
| `start /wait program`, a program by name | `LaunchProcess` (wait, `RETURNCODES`, `VARNAME`) |
| `msiexec …` | `LaunchProcess`; better the recipe `msi-install` / `msi-uninstall` / `msi-update` |
| `reg add` | `CreateRegKey`, `SetRegValue` |
| `reg delete` | `DeleteRegValue`, `DeleteRegKey` |
| `reg query` | `EvalVar` `Registry` (a missing value gives `NOTFOUND`) |
| `reg import file.reg` | individual `SetRegValue` actions (the Studio can also import a .reg file into actions), or `LaunchProcess` `reg.exe import` |
| `net stop`, `sc stop` | `StopService` |
| `net start`, `sc start` | `StartService` |
| `sc delete` | `DeleteService` |
| `sc config`, `sc create` | no building block: `LaunchProcess` `sc.exe` |
| `taskkill /im`, `/pid` | `TerminateProcess` |
| `tasklist \| find` | `EvalVar` `ProcessInfo` |
| `timeout /t`, `ping -n` used as a pause | `Wait` `Duration` |
| waiting for a program to end | `Wait` `ProcessTermination` |
| `net use X: \\server\share` | `MountShare` (account entered in the Studio) |
| `net share name=path` | `CreateShare`; `net share name /delete` → `RemoveShare` (share name only) |
| `net user name /add` | `CreateUser` (password entered in the Studio); `/delete` → `DeleteUser` |
| `net localgroup group /add` | `CreateGroup`; `net localgroup group user /add` → `AddUserToGroup`; `/delete` → `RemoveUserFromGroup` / `DeleteGroup` |
| `icacls`, `cacls` | `Acl` (file, folder; also registry and printer) |
| `regsvr32 /s`, `/u` | `RegisterComponent` |
| shortcuts created by a helper script (`WScript.Shell`) | `CreateShortcut`, `DeleteShortcut` |
| `curl`, `bitsadmin`, `certutil -urlcache` | `DownloadFile` |
| `tar -xf`, `expand` of a zip | `Unzip` |
| `for %%f in (…)`, `for /f` | a counted loop with `Label` / `GotoLabel` (recipe `wait-retry` shows the pattern) only when the list is short and fixed; otherwise keep the loop embedded |
| `findstr` on a file | `EvalVar` `TextFile` + `Conditional` `CONTAINS`, or embedded |
| `shutdown /r` | do not restart from the script: let the job handle the restart (exit code 3010 as success plus message), unless the user decides otherwise |

## PowerShell → building block

| PowerShell | bDS |
|---|---|
| `Copy-Item` | `CopyFiles` |
| `Move-Item`, `Rename-Item` | `MoveFileOrFolder` |
| `Remove-Item` (files) | `DeleteFiles`; (folders, `-Recurse`) `DeleteFolder` |
| `New-Item -ItemType Directory` | `CreateFolder` |
| `Set-Content`, `Out-File`, `Add-Content` | `CreateFile` (overwrite / append; ANSI or UTF-8 with BOM) |
| `Test-Path` | `EvalVar` `FileInfo` (or `Registry`) → `Conditional` |
| `Get-Content` | `EvalVar` `TextFile` |
| `New-Item` / `Set-ItemProperty` / `New-ItemProperty` on `HKLM:` `HKCU:` | `CreateRegKey`, `SetRegValue` |
| `Remove-ItemProperty`, `Remove-Item` on the registry | `DeleteRegValue`, `DeleteRegKey` |
| `Get-ItemProperty` (one value) | `EvalVar` `Registry` |
| `Start-Process -Wait`, `& program` | `LaunchProcess` |
| `Stop-Process` | `TerminateProcess`; `Get-Process` → `EvalVar` `ProcessInfo` |
| `Start-Service`, `Stop-Service`, `Restart-Service` | `StartService`, `StopService`, recipe `service-restart` |
| `Start-Sleep` | `Wait` `Duration`; `Wait-Process` → `Wait` `ProcessTermination` |
| `Invoke-WebRequest -OutFile` | `DownloadFile` |
| `Expand-Archive` | `Unzip` |
| `New-LocalUser`, `Remove-LocalUser`, `New-LocalGroup`, `Add-LocalGroupMember` | `CreateUser`, `DeleteUser`, `CreateGroup`, `AddUserToGroup` |
| `New-SmbShare`, `Remove-SmbShare`, `New-PSDrive` / `New-SmbMapping` | `CreateShare`, `RemoveShare`, `MountShare` |
| `icacls`, `Set-Acl` (simple grants) | `Acl` |
| `if`, `-eq -ne -gt -lt -like -match` | `Conditional` (`=`, `<>`, `>`, `<`, `MATCHES` for wildcards; a regular expression has no counterpart) |
| string work: `.Substring`, `.Replace`, `.Split` | `EvalVar` `SubString`, `StringReplacement`, `StringToken` |
| `Get-Package`, uninstall-key lookups | `EvalVar` `InstalledSoftwareInfo`, in both lists (without and with x64 mode, `variables.md`); children `.DisplayVersion`, `.UninstallString`, `.Publisher` |
| `Write-Host`, `Write-Output` | see `echo` above |
| `throw`, `exit 1` | `EndBDS` mode error with a message |
| `try { } catch { }` | `ignore_error: 1` + `Conditional {BDScript.LastResult} = FAILED` |

## What stays embedded

Keep as `RunEmbeddedScript` (PowerShell, from the standard template) or `RunEmbeddedCmd`:

- loops over lists that are only known at run time (all profiles, all files matching a rule, all sub-keys),
- pipelines that filter or calculate (`Where-Object`, `Sort-Object`, `Measure-Object`), WMI/CIM queries, .NET calls, regular expressions, JSON or XML that is edited rather than read,
- anything where one PowerShell line would become a dozen actions without being clearer.

Each embedded rest starts with a `Why embedded:` line naming what no building block can do (SKILL.md rule 12). Cut it small: one embedded step per purpose, values in through `{Var}` at the top of the script, the result out through the exit code (decisions) or a result file (text). The steps around it (copy, registry, services, start program, messages) become native actions. If nearly everything would stay embedded, say so and recommend the recipe `powershell-step` with the original script inside instead of a conversion in name only.

GUI steps in the source (`SendKeys`, AutoIt calls) are not converted to GUI actions (SKILL.md rule 8): propose silent parameters or configuration files.
