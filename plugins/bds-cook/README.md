# bDS-Cook

Skills for baramundi Deploy Script (bDS).

Version: see `skills/bds-cook/VERSION` and `skills/bds-cook/CHANGELOG.md`.

Unofficial community plugin. It creates, reviews and modifies baramundi Deploy Scripts (.bds, XML)
for baramundi Automation Studio 2026 R1, and answers in the user's language; everything inside a script is written in English.

Skills: `bds-cook` (core: knowledge, rules, references, templates, recipes, generator and checker script)
plus the commands `bds-cook-new`, `bds-cook-quick`, `bds-cook-review`, `bds-cook-modify`, `bds-cook-harden`, `bds-cook-convert`,
`bds-cook-migrate`, `bds-cook-explain`, `bds-cook-testplan`, `bds-cook-docs`, `bds-cook-lookup`, `bds-cook-learn`.
Options after any command: `short`, `thorough`, `no-comments`, `file-only`, `no-standards`, `2620`.

Example: `/bds-cook-new short install 7-Zip silently from {DIP}`

New scripts follow fixed standards (header, sections, parameters, clear exits) that you can change or
switch off. Your name and company come from your own file `bds-user.ini`, never from the plugin;
a sample is in `skills/bds-cook/templates/`.

Generated scripts must be imported and tested in Automation Studio before use in production.
