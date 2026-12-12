# Recipes

A recipe is a complete, tested-by-the-checker flow for a common task, in standards (`standards.md`). Start from a recipe whenever one fits; it is faster and safer than composing the same flow again. Adapt it afterwards like any plan.

```
python scripts/bds_tool.py new --recipes                 list
python scripts/bds_tool.py new --recipes msi-install     what it does, its exits, the values it needs
python scripts/bds_tool.py new Name.bdsplan --recipe msi-install --title "…" --description "…" --set "App Name=…" --set "Msi File=…" --set "Log Name=…"
python scripts/bds_tool.py build Name.bdsplan Name.bds
```

`new` puts the header of the template on top and fills the recipe's own placeholders from `--set`. A value you do not pass stays in the plan as `[[Name]]`, and `build` refuses the script until it is filled. Never fill a placeholder with a guess: ask the user (silent parameters, product code, display name are facts only they or the vendor know).

| Recipe | Task | Values (`--set`) |
|---|---|---|
| `msi-install` | install an MSI silently; skip if installed (32- or 64-bit list); 3010 = restart pending | App Name, Msi File, Log Name |
| `exe-install` | install an EXE setup silently; skip if installed | App Name, Setup File, Silent Options, Success Codes |
| `msi-update` | install or update an MSI only if missing or older than a target version | App Name, Target Version, Msi File, Log Name |
| `msi-uninstall` | uninstall an MSI product by product code; skip if not installed | App Name, Product Code, Log Name |
| `uninstall` | uninstall a non-MSI product with its own uninstall command | App Name, Silent Options, Success Codes |
| `registry-set` | set an HKLM value in the 64-bit registry and read it back | Registry Key, Value Name, Value |
| `service-restart` | restart a service and confirm it is running | Service Name |
| `file-deploy` | copy files from the DIP and confirm they arrived | Source Folder, File Pattern, Target Folder, Check File |
| `powershell-step` | run a PowerShell script from the standard template, return one line as job message | PowerShell File, Log Name |
| `wait-retry` | wait for a file with a counted retry loop | File Path |
| `log-file` | append lines to an own log file through a subroutine | Log Name, First Message |
| `client-variable` | write a value into a custom client variable of the bMS with `BMACmd.exe` | Category, Variable Name, Value |

## Using a recipe well

- **Messages** in the recipes are English, like every text in a script (language rule in `SKILL.md`). Keep them English; adapt the wording to the task.
- **Parameters** sit in SETUP. Change values there, not in the actions.
- **Combine** recipes by copying sections: e.g. the CHECK of `msi-update` in front of an `exe-install`, or the `WriteLog` subroutine of `log-file` into any script. Keep one header, one set of sections, one final `EndBDS`.
- **Remove** what the task does not need (e.g. VERIFY by installed software when the product does not register itself: verify by file or registry value instead), and say so in the hand-over.
- After changes run `build` again and report with `summary` (`standards.md`, "Hand-over").

## What the recipes rely on

Every recipe builds with 0 errors and 0 risks; the self-test of the skill rebuilds all of them. Their building blocks ran in the Studio tests (see the section files), and tests 4.1 and 4.2 (09.12.2026) ran the mechanics the recipes add on top:

| Point | Used in | Status |
|---|---|---|
| `EvalVar` `InstalledSoftwareInfo`: `FOUND` / `NOTFOUND`, unknown product is no error, children `.UninstallString` `.DisplayVersion` | install and uninstall recipes | confirmed |
| The lookup sees 32-bit products only without x64 mode and 64-bit products only in x64 mode; `FindApp` looks in both and sets `{AppView}`; wildcards in the name | install and uninstall recipes | confirmed |
| `CopyFiles` `overwrite` (bit 1); without it existing files stay and the action still succeeds | `file-deploy` | confirmed |
| `SetRegValue` `create-if-missing` (bit 1); without it a missing key fails | `registry-set` | confirmed |
| Variables inside `REGKEY`, `REGVALUENAME`, `VALUE`, `SERVICENAME`, `COMMAND`, `CopyFiles` fields | several | confirmed |
| `cmd.exe /c "{UninstallString} {SilentOptions}"`, exit code outside the list = `FAILED` with the code in the variable | `uninstall`, install recipes | confirmed |
| Counted retry loop with `Label` / `GotoLabel` | `wait-retry` | confirmed |
| Log subroutine (`CreateFile` append, missing folder is created) | `log-file` | confirmed |
| PowerShell template: result file, log, `trap` → exit 99 | `powershell-step` | confirmed |
| Service probe by PowerShell (exit 0 / 2 / 3) | `service-restart` | confirmed |
| `EndBDS` inside a subroutine ends the script | `msi-update` | confirmed |
| Version check: states 2 (not installed), 3 (current), 4 (older), 5 (target is no version number); wildcard name | `msi-update` | confirmed. State 5 for a product listed without a version number: by logic, no such run |
| In x64 mode `cmd.exe` is the 64-bit one, so the uninstaller of a 64-bit product runs in the 64-bit view | `uninstall` | confirmed |
| `{BMAPath}\BMACmd.exe` exists and runs; `SetCustomVar` writes the value of an existing string variable, and it shows up in the bMC | `client-variable` | confirmed (test 4.3). Exit code 0 also came back for a variable that was probably not defined, so 0 alone is no proof: a typo in category or name goes unnoticed |

Name the points that are not "confirmed" in the hand-over when the script uses them.

**No date or time variable:** `{Date}`, `{Time}`, `{Now}` do not exist. The log subroutine writes lines without a timestamp; where one is needed, use the PowerShell template (it writes timestamps itself).

**Installed software and bitness:** `FindApp` sets `{App}` (`FOUND` / `NOTFOUND`) and `{AppView}` (`x86` or `x64`, the list where the product was found). If a product is installed in both bitnesses, the 32-bit one is found first. The lookup also finds entries that Windows hides from its list of apps (`variables.md`).

## Writing a new recipe

A recipe is a plan file in `recipes/`: note lines on top (`# Recipe:` one-line summary, `# Values:`, `# Exits:`), then the line `#@body`, then the six sections with their actions. Placeholders for values are `[[Capitalised Words]]`. It must build with 0 errors once its values are set.
