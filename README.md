<p align="center">
  <img src="assets/banner.png" alt="bDS-Cook – Deploy Script Kitchen" width="100%">
</p>

# bDS-Cook

Skills for Claude, Microsoft Copilot Cowork and ChatGPT that **create, review and modify baramundi Deploy
Scripts** (`.bds`) for baramundi Automation Studio. Describe in your own words what should happen on the client, answer a few questions,
and get a `.bds` file that opens in the Studio, together with a hand-over sheet that says how to test it.
bDS-Cook is built as a Claude skill; every release also offers matching editions for Microsoft Copilot Cowork and
ChatGPT with the same knowledge, generator and checker (see [Install](#install)).

> **Unofficial community project.** Not a product of baramundi software GmbH and not reviewed by baramundi.
> Always run a generated script on a test device before you use it in production.

Target: baramundi **2026 R1** (format version 2420); format version 2620 for 2026 R2 is available on request.

## Highlights

- **Scripts that open in the Studio, every time.** bDS-Cook never writes XML by hand. A generator builds the
  `.bds` from a readable plan, byte-identical to what the Studio itself saves, and a checker with more than 170
  rules has to report **0 errors** before a file is written.
- **Knowledge tested in the Studio, not guessed.** 50 building blocks, option bit masks, return values and run-time
  behaviour were confirmed in more than 15 test series in Automation Studio 2026 R1. Every value is marked
  **confirmed**, **help** or **assumption**, and every assumption a script relies on is listed for you.
- **An interview like a good colleague.** Before building, the skill asks only what it needs, as question cards
  with a recommendation, then writes a `SPECS.md` you confirm. Nothing is built on a guess.
- **Production-ready by default.** A fixed header, clear sections, explicit error handling after critical steps, a
  log, a result message at every exit, 64-bit switching where needed.
- **Your own templates.** Bring your own script header and your own PowerShell template: copy the sample, adapt
  it to your company standard, and enter the paths in `bds-user.ini` (`script_template`, `powershell_template`).
  Every new script and every embedded PowerShell step then starts from your template, placeholders filled in.
- **A hand-over sheet with every script.** Flow, parameters, exits and messages, what you still do in the Studio,
  and numbered test cases for F5 – so a colleague can test and approve it.
- **Native building blocks first.** PowerShell or CMD only where no block can do the job, cut to the smallest
  piece, with a reason in the script. Embedded PowerShell is syntax-checked.
- **Safe changes to existing scripts.** A change touches only what you asked for; every other action stays
  byte-identical, and you get a diff action by action. Vendor scripts and unknown header elements are preserved.

## What it does

| Command | What you get |
|---|---|
| `/bds-cook-new` | a new script after a short interview: questions as cards with a recommendation, a `SPECS.md` you confirm, then the build |
| `/bds-cook-quick` | a new script without questions; every assumption is listed at the end |
| `/bds-cook-review` | findings by severity (error, risk, note) with action numbers; nothing is changed |
| `/bds-cook-modify` | a targeted change; every untouched action stays byte-identical, with a diff |
| `/bds-cook-harden` | error handling, checks, clear exits and a header for an existing script |
| `/bds-cook-convert` | a batch file or PowerShell script rebuilt from native building blocks |
| `/bds-cook-migrate` | switch between format versions 2420 and 2620 |
| `/bds-cook-explain`, `/bds-cook-docs` | the flow in words, glossary and decisions |
| `/bds-cook-testplan` | step-by-step test instructions for the Studio |
| `/bds-cook-lookup`, `/bds-cook-learn` | look up a building block; feed a Studio test result back into the references |

In ChatGPT start with `@bDS-Cook` (for example `@bDS-Cook review`) or call a command as `$bds-cook-review`.

You do not need the commands: just ask, for example

```
Write a baramundi script that installs {DIP}\7-Zip\7z.msi silently and treats 3010 as success.
Check this .bds and tell me what could go wrong. (with a .bds attached)
Add a check to Install_App.bds that ends with an error if the service is missing.
```

The skill talks to you in your language. Everything inside a script (comments, names, messages) is English
unless you ask for another language.

## What it knows

- **All Studio sections** except GUI automation (planned and reviewed only, because search criteria are only
  reliable when recorded): files and folders, registry, services and processes, program flow, conditions and
  loops, variables, user interaction, users, groups, shares and permissions, network, system functions.
- **Variables and expressions:** bMS variables (also for other platforms), job parameters, calculated expressions
  with their functions and error values, and what a job really sees at run time (LocalSystem, `HKCU` =
  `HKU\.DEFAULT`, 32-bit process).
- **Server-side actions** and the **bConnect API 2.0** (all 264 operations of its 12 modules, with a ready
  PowerShell pattern), including access data kept in variables of the logical group.
- **12 recipes** for everyday jobs: MSI install, update and uninstall, EXE install, uninstall, file deploy, registry,
  service restart, wait and retry, log file, client variable, PowerShell step.
- **The BMA command line**, the format versions 2420 and 2620, and vendor scripts (recognised and left untouched).

## Why a skill for this

A `.bds` file is XML, but the Studio is strict about it, and a language model on its own gets it wrong:

- **Encoding and layout:** ISO-8859-1 with CRLF, the Studio's element order and line layout, quirks in element
  names, option values stored as bit masks.
- **Behaviour you only learn by testing:** which option bit does what, what a building block returns when the
  target is missing, how variables, job parameters and calculated expressions behave at run time.

bDS-Cook solves both: the generator and checker take care of the file, and the references hold what was
learned in the Studio.

## What is verified

- **Studio tests:** more than 15 test series in Automation Studio 2026 R1; every confirmed value names its test.
- **Self-test** of checker and generator (102 cases), a **round-trip test** (`.bds` → plan → `.bds`,
  byte-identical) over 93 Studio files and 3,000 generated actions, and **16 eval cases** (create, modify,
  review, explain) with 177 automatic checks. All of it runs on every build (maintained outside this repository).

## Install

**Claude Code (plugin marketplace)**

```
/plugin marketplace add Felix-Foerster-IT-Solutions/bds-cook
/plugin install bds-cook@bds-cook
```

**claude.ai (Claude desktop app or web)**

Download `bds-cook-claude-plugin-<version>.zip` from the [releases](../../releases) and upload it under
**Plugins** in the sidebar > **Add** > **Upload plugin**. Code execution must be on. The release also holds single skill ZIPs and a
ZIP for `~/.claude/skills/`.

**Microsoft Copilot Cowork**

bDS-Cook is built as a Claude skill. Each release also holds `bds-cook-copilot-cowork-<version>.zip`, a matching
edition for Microsoft Copilot Cowork with the same knowledge, generator and checker, repackaged for Cowork's limits.
This edition is offered only as a release download, not as files in this repository.

Download the ZIP from the [releases](../../releases). In the Microsoft 365 Copilot app, open **Plugins** in the side
menu, select the **Cowork** tab at the top, then **Add** > **Upload** and choose the ZIP. Your tenant may need to allow custom uploads; an admin can also deploy it
to groups or the whole organisation in the Microsoft 365 admin center. A Microsoft 365 Copilot licence is required,
and Cowork on mobile does not support custom plugins. The commands work as in Claude, for example `/bds-cook-review`.

**ChatGPT (desktop app or web)**

Each release also holds `bds-cook-chatgpt-<version>.zip`, the same skills as a ChatGPT plugin (with the generator and
checker), tested in the ChatGPT desktop app on Windows and in the browser. Like the Cowork edition it is offered only
as a release download, not as files in this repository.

Download the ZIP from the [releases](../../releases). In ChatGPT open **Plugins** in the sidebar, upload the ZIP as your
own plugin and select **Install plugin** (in the browser the button may read **Connect**). Start each request with
`@bDS-Cook`, for example `@bDS-Cook new short install 7-Zip silently from {DIP}`; the commands also work as
`$bds-cook-review` and so on. Whether you can upload plugins depends on your plan and workspace settings.

In the desktop app the files land in the chat's working folder: without a project in
`Documents\Codex\<date>\<chat name>`, or in the folder you attach to a project (**Edit project** > **Add folder**).
To change an existing script, copy it into that folder first.

### Your name and settings

Your name and company are not part of the skill, and it never takes them from your account or profile. Put them into `bds-user.ini` in your script folder or in
`<user folder>\.bds-cook\` (sample: `plugins/bds-cook/skills/bds-cook/templates/bds-user.sample.ini`). The skill asks once if it
finds none. The same file sets the format version and can point to your own header templates.

## The tool on its own

The checker and generator are plain Python 3 (standard library only) and work on their own. They are in
`plugins/bds-cook/skills/bds-cook/scripts/`:

```
python scripts/bds_tool.py check  Script.bds              check an existing script
python scripts/bds_tool.py plan   Script.bds Work.bdsplan  turn a script into an editable plan
python scripts/bds_tool.py build  Work.bdsplan New.bds    build (writes only with 0 errors)
python scripts/bds_tool.py diff   Old.bds New.bds         what changed, action by action
python scripts/bds_tool.py explain Script.bds             numbered outline
```

On Windows use `py -3` if `python` opens the Store. Output lines are `ERROR` (the file would be broken or
wrong), `RISK` (runs, but may not do what you want) and `NOTE`. Exit codes: 0 = no errors, 1 = errors found,
2 = wrong usage. If PowerShell is installed, embedded PowerShell is syntax-checked too; without it a simple
check of brackets, quotes and here-strings runs.

## Privacy

The skill sends nothing anywhere by itself. Scripts and answers stay in your conversation and your folders.
Do not paste passwords, internal server names or customer data into a conversation; the skill never puts plain
text passwords into a script and leaves encrypted fields for you to fill in the Studio.

## Contributing

Found a wrong value or a building block that behaves differently? Open an issue with:

- the Studio version (e.g. 2026 R1),
- a small `.bds` that shows it: create the action once in the Studio, save, attach,
- what you expected and what happened (job log or result file).

Remove internal paths, server names, accounts and passwords first. Results from the Studio are the source of
truth for this project; a change to the references needs a test or a passage from the baramundi documentation.

See `CHANGELOG.md` for every change.

## Credits

Developed by Felix Förster // IT Solutions together with [Claude](https://claude.ai) (Anthropic), which wrote most of
the code and references from his Studio exports and tests.

## License

[MIT](LICENSE). baramundi, baramundi Management Suite and Automation Studio are names of baramundi software
GmbH; this project is not affiliated with or endorsed by baramundi software GmbH.
