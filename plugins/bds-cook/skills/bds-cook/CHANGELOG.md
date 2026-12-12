# Changelog

All notable changes to bDS-Cook. Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions follow [Semantic Versioning](https://semver.org/):

- **MAJOR**: breaking change for users (commands renamed or removed, schema/target version dropped, installation changed).
- **MINOR**: new capability (new command, new checker rules, new action types or references).
- **PATCH**: corrections (wrong values in references, false alarms fixed, wording).

## [Unreleased]

## [1.0.0] - 2026-12-12
First public release: https://github.com/Felix-Foerster-IT-Solutions/bds-cook
### Added
- Core skill `bds-cook` and 12 slash commands: new, quick, review, modify, harden, convert, migrate, explain, docs, testplan, lookup, learn.
- Generator and checker (`scripts/bds_tool.py`, Python 3 standard library only): `.bds` files byte-identical to Automation Studio, written only with 0 errors; findings as ERROR, RISK and NOTE.
- References for 50 building blocks of Automation Studio 2026 R1 (all sections except GUI automation), with every value marked confirmed, help or assumption.
- bMS variables, job parameters, calculated expressions, execution context, server-side actions and the bConnect API 2.0.
- Interview with question cards, `SPECS.md` and the hand-over sheet with F5 test cases.
- Standards with header and PowerShell templates, user file `bds-user.ini`, 12 recipes.
- Format versions 2420 (2026 R1) and 2620 (2026 R2).
