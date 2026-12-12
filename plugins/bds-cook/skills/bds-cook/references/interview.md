# Interview before the script (grilling)

Adopted from the interview in Matt Pocock's skill `grill-with-docs` (there: `grilling`), adapted to bDS. During the interview keep the glossary and decisions according to `project-docs.md`: as soon as a term is clarified or a decision is made, record it immediately. After the interview everything settled goes into `SPECS.md`, the source the script is built from.

Interview the user relentlessly until you reach a shared understanding of the script. Map this as a **decision tree**: every decision branches into the decisions that hang off it.

## Rounds and frontier

Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask *now* without guessing at answers you haven't heard yet. Ask the whole frontier in one round: number each question and give your recommended answer. Then wait for the answers.

Every question goes out as a **question card**: template, card rules, round check and an example are in SKILL.md, section "Asking the user: the question card". Use that card for every round, the first and the tenth alike; numbers run on from round to round (F1 to F5, then F6 …).

Each answered round reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. Recompute the frontier and ask the next round. A question whose answer depends on another question still open in this round belongs to a *later* round.

The user may answer tersely ("F1 yes, F2 no, rest as recommended"). "Go ahead with your recommendations" ends the interview: decide all open points as recommended and record that in the decisions.

Never cap or shorten a round: ask the whole frontier, however many cards that takes (the option `short` is the only exception, `commands.md`).

## Facts are your job, decisions are the user's

**Facts** you find yourself, never the user: what a building block can do, which values a field takes, what is in a supplied script, an export, an Install.ini or the conversation so far. Sources: the section files in `references/`, `examples/`, existing `.bds` files, glossary and decisions. In Claude Code you may dispatch a sub-agent for this; don't block on it: only the questions that depend on that fact wait, ask the rest of the frontier now.

What no document can answer (installer parameters of a third-party product, paths in the user's environment) is a fact only the user knows: then ask, with a suggestion where to find it.

**Decisions** belong to the user: put each one to them and wait.

## The bDS decision tree

Starting point for every script. Branches already settled by the request are not asked. Small scripts have a small tree.

```
Purpose (what is different on the client after the run?)
├── Recipe: does a ready-made flow fit (recipes.md)? → its values are the next questions
├── Building blocks: which block does each step (a fact you look up, SKILL.md rule 12)? → only where none fits: embedded script, with its reason
├── Target system: Windows versions, 32/64-bit, OS language, client/server
│   ├── baramundi version of the Studio that will open the script → format version 2420 or 2620
│   ├── x64 mode needed? (64-bit registry, {%ProgramFiles%}, System32, 64-bit programs) → SetX64Mode
│   └── Group/account names language-dependent? → SID instead of name
├── Execution context: System/service account or user? Is someone logged on?
│   ├── Runs on the client or as a server-side action on the bMS server (server-side.md)? → no dialogs, server paths, #DELAYJOB# limit, bConnect (bconnect.md)
│   ├── HKCU / user paths / shortcuts for the logged-on user (a job runs as LocalSystem: HKCU = HKU\.DEFAULT, test 7.1)
│   └── User interaction possible? → message, prompt, timeout, default choice
├── Sources: {DIP}, UNC, download URL; exact file names
│   ├── Installer type (MSI, EXE, script) → silent parameters
│   │   └── Return values: what counts as success (0, 3010, 1641 …)?
│   │       └── Reboot: script, job, or not at all?
│   └── Network access in x64 mode? → switch mode
├── Preconditions: already installed? version? process running? disk space?
│   └── Second run: what if the target state is already there (and the source maybe gone)? → early exit with success
│   └── Reaction: skip, abort, update, terminate process?
├── Proof of the result: how does the script see that it worked (installed software, file, value, service)?
├── Target: install path, registry (hive!), config files, shortcuts
├── Feedback to baramundi: job message (EndBDS), mode success/error/return value
│   └── Value from a script into a variable? → PowerShell
├── Error handling: which step aborts, which continues (ignore_error)?
├── Secrets: passwords/accounts? → leave empty, enter in the Studio, logging off
├── Parameters: which values will change with the next version or differ per site? → SETUP variables
│   └── Who sets each value: fixed in the script, or typed in per job? → job parameter (job-parameters.md)
└── Metadata: script name (title), description, version, file name
    └── Author and company: from the user file; ask only if there is none, with no suggested name (standards.md)
```

Typical first round: purpose (if unclear), target system, execution context, sources.

**Unanswered cards:** a card the user skips counts as "as recommended"; the author card has no recommendation (see above), so skipping it means placeholders.

Facts you look up instead of asking: whether a user file exists and what it says (`bds_tool.py user`), which recipes exist and which values they need (`bds_tool.py new --recipes NAME`). Whether the standards apply is not a question: they do, unless the user switched them off.

## End

The interview is done when the frontier is empty: every branch visited, nothing silently assumed. Before you call it done, run the **gap check**: walk the tree once more and hold the answers against the standards (`standards.md`, rules 1 to 9: early exit and second run, verify, explicit errors, fallback message, secrets) and against every branch below an answer the user gave. Every gap you find is a new card in one more round. Only when the gap check finds nothing, write `SPECS.md`.

**The specs round has one card only:** the confirmation `❓ **F<n>** - **Specs bestätigen**`. It never carries a question about a requirement. If writing `SPECS.md` reveals something still open, the interview was not done: do not show the specs, ask that round first, then write `SPECS.md` again. A change the user asks for in their answer to the confirmation is put into `SPECS.md`, and the confirmation card is asked again, alone.

Then write `SPECS.md` (`project-docs.md`, section "SPECS.md") with every answered card, and put it to the user with one question card. **Only after the user confirms the specs** re-read `SPECS.md` completely and start the plan from it (SKILL.md, workflow Create).
