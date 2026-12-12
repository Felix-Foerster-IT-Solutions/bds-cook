# Keeping glossary, decisions and specs

For every script (or group of related scripts) there are three short documents. They record what the interview clarified, so later changes and reviews can build on it. Write their content in the user's language (they are for the user, not part of the script); texts that go into the script (messages, names) stay English in them.

| Document | Holds | Written |
|---|---|---|
| `GLOSSARY.md` | the project's terms, one name each | during the interview, the moment a term is settled |
| `DECISIONS.md` | the non-obvious decisions and why (D1, D2 …) | during the interview, the moment a decision is made |
| `SPECS.md` | everything the script must do: every settled answer as a requirement (R1, R2 …), the flow outline, exits, parameters | after the interview, in one go; the script is built from it |

The glossary and the decisions explain; `SPECS.md` is complete. A requirement in `SPECS.md` uses the glossary's terms and points to its decision (`D2`) instead of repeating the reasoning.

## Where they live

- **Claude Code / file system:** in the folder next to the `.bds` files, subfolder `bds-docs/`:
  - `bds-docs/GLOSSARY.md`
  - `bds-docs/DECISIONS.md`
  - `bds-docs/SPECS.md` (one per script: when the folder holds more than one script, `bds-docs/SPECS-<script name>.md`)
  Read existing files first and extend them, never overwrite. Create the folder only when the first entry arises.
- **claude.ai / no file system:** keep the documents in the conversation. After each new decision a one-liner is enough ("Decision D3 recorded: …"). On request (`/bds-cook-docs`) or at the end of the script output them as Markdown files. `SPECS.md` is written out in full after the interview (as a file where files can be created, otherwise as one Markdown block in the conversation). If the user uploads earlier versions, continue from them.

## GLOSSARY.md

Only project-specific terms, no general bDS terms (those are in the references). Short, one term per row.

```markdown
# Glossary <project/script>

| Term | Meaning in the script | Variable / path |
|---|---|---|
| Target version | Version that must be installed after the run | `{TargetVersion}` = 24.08 |
| Config file | User-independent settings of the app | `C:\ProgramData\Vendor\App\config.ini` |
```

Rules: exactly one name per term; note synonyms under "Meaning" as "also: …" and use only the glossary name in the script. Variable names in the script should match the glossary terms.

## DECISIONS.md

Short, numbered entries. Only decisions that are not obvious and that someone might question later.

```markdown
# Decisions <project/script>

## D1 – Exit code 3010 counts as success (08.12.2026)
Context: The installer returns 3010 when a reboot is required.
Decision: `RETURNCODES` = `0;3010`, the baramundi job handles the reboot.
Consequences: The script itself does not reboot.
```

Rules: never delete. If a decision is revised, add a new entry and append "superseded by D7" to the old one. Mark assumptions still to be verified in the Studio with "(unverified)" and update them after the test.

## SPECS.md

Written when the interview ends (frontier empty, or "go ahead with your recommendations"), before any plan file. Purpose: nothing the user answered is lost or softened on the way to the script. It is the only source the script is built from (SKILL.md, workflow Create).

**Completeness criterion:** every question card number answered in the interview (F1 … Fn) appears in at least one requirement or table row; every decision D… that affects the script is cited; every exit message and every parameter value is written out word for word. A requirement that came from the original request instead of a card cites `(request)`; one you decided yourself without asking cites `(assumption A<n>)`.

**Fixed form:** always all 12 sections, in this order, each as `## <number> <heading>` exactly as listed (English, or the German set for German users). A section with nothing to say gets `none` / `keine`, never an empty body and never a missing heading. Requirements as `- **R<n>** <sentence> (<sources>)`, numbered without gaps. Coverage as a table `| R<n> | <action numbers> |`, written `pending` / `nach dem Bau` until the script is built. `bds_tool.py specs` checks all of this (⚙).

Template (German headings: 1 Zweck · 2 Umfang · 3 Umgebung · 4 Parameter und Eingaben · 5 Anforderungen · 6 Ablauf · 7 Ausgänge und Meldungen · 8 Eingebettete Skripte · 9 Im Studio auszufüllen · 10 Annahmen zum Prüfen · 11 Abnahmetest · 12 Abdeckung):

```markdown
# SPECS <script title> (<date>, version <script version>)

Status: confirmed by the user on <date> | assumptions only (/bds-cook-quick)
Sources: interview F1–F<n>, decisions D1–D<m>, glossary

## 1 Purpose
<one paragraph: what is different on the client after the run>

## 2 Scope
- In: <…>
- Out: <… what the script deliberately does not do>

## 3 Environment
<target systems, 32/64-bit and x64 mode, format version (2420/2620), account the job runs as, logged-on user, network access>

## 4 Parameters and inputs
| Name (glossary) | Value | Set where (fixed / SETUP / job parameter / bMS variable) | Source |
|---|---|---|---|
| Target version | 24.08 | SETUP `TargetVersion` | F3 |

## 5 Requirements
- **R1** <one testable sentence: what the script does or guarantees> (F2, D1)
- **R2** …

## 6 Flow
Sections as in the standards; one line per action as it will appear in the Studio, with its building block.
1. SETUP: SetVar TargetVersion = 24.08 (R1)
2. CHECK: EvalVar InstalledSoftwareInfo … (R2)
…

## 7 Exits and messages
| When | Mode | RETURNMESSAGE (English, exact) |
|---|---|---|
| already current | success | 7-Zip is already at version 24.08 or newer, nothing to do |

## 8 Embedded scripts
| Step | Language | Why embedded (no building block can …) |
|---|---|---|
or: none, the script is fully native.

## 9 To fill in in the Studio
<encrypted fields, accounts, SIDs; or: none>

## 10 Assumptions to verify
- **A1** <assumption, and how to verify it in the Studio>

## 11 Acceptance test
<how to prove it works: F5 runs, cases (fresh client, already current, older version), what to look at>

## 12 Coverage
pending (filled after the build)
```

After the build, section 12 becomes one row per requirement:

```markdown
## 12 Coverage
| Requirement | Actions |
|---|---|
| R1 | 20, 21, 22 |
| R2 | 24, 25, 26 |
```

**Rules**
- Write it in one go after the interview, run `python scripts/bds_tool.py specs bds-docs/SPECS.md` and fix every `[ERROR]`, then put it to the user with one question card (`❓ **F<n>** - **Specs bestätigen**: …`, recommendation `➡️ **Ja**: …`). Changes: update the file, ask again.
- Before the plan is written, re-read the whole file; build from its text. After the build fill in section 12 and run `python scripts/bds_tool.py specs bds-docs/SPECS.md --script Name.bds`: it also checks that every requirement has actions that exist, every message of the script stands word for word in section 7, and section 8 matches the embedded steps. Deliver only with 0 errors. A value that differs between the conversation and `SPECS.md` is decided by asking, not by picking one.
- Change of a confirmed spec (later in the conversation or in Modify): edit the requirement, add `(changed <date>, F<n>)`, keep the number; new requirements get the next free number; removed ones stay with `(dropped <date>)`. Never renumber: the coverage table and later changes refer to the numbers.
- `/bds-cook-quick`: written from the request alone, every open point as an assumption `A<n>`, status "assumptions only"; no confirmation card, but the re-read before the plan applies.

## When to ask instead of record

If a decision contradicts the glossary, an earlier decision or a rule from SKILL.md: name the contradiction first and let the user decide.
