# Section: Registry („Registry bearbeiten“)

> **Status:** XML structure **confirmed** by Felix Förster // IT Solutions' export `examples/Gesamt.bds` (08.12.2026, 2026 R1). Meanings from the baramundi help. Numeric values of bitmasks and selection lists are, where marked, **assumption** until tested. Common attributes, conditions and variable syntax see `base-structure.md`.

bDS runs as 32-bit: for 64-bit branches run `SetX64Mode` with `MODE` 1 first.

| Action | `type` | Elements |
|---|---|---|
| Create registry key | `CreateRegKey` | `REGISTRY`, `REGKEY` |
| Delete registry key | `DeleteRegKey` | `REGISTRY`, `REGKEY` |
| Set registry value | `SetRegValue` | `REGISTRY`, `REGKEY`, `REGVALUENAME`, `VALUE`, `REGVALUETYPE`, `OPTIONS` |
| Delete registry value | `DeleteRegValue` | `REGISTRY`, `REGKEY`, `REGVALUENAME` |

`REGKEY` without hive, e.g. `Software\Vendor\Product`.

**`REGISTRY`** is the Windows hive constant as a decimal number. Confirmed: `2147483649` = HKEY_CURRENT_USER. By Windows constants (assumption): 2147483648 HKEY_CLASSES_ROOT · **2147483650 HKEY_LOCAL_MACHINE** · 2147483651 HKEY_USERS · 2147483653 HKEY_CURRENT_CONFIG. (In `EvalVar`, however, the hive is plain text.)

**Confirmed (test 1.7, 08.12.2026):** `REGISTRY` 2147483650 = HKLM; `REGVALUETYPE` 1 = String (REG_SZ), 4 = DWord. Without `SetX64Mode` the key landed in the 32-bit view (WOW6432Node), and `EvalVar` `Registry` reads the same view. `EvalVar` `Registry` on a missing value → `NOTFOUND`. CreateRegKey, DeleteRegValue, DeleteRegKey all work.
**`REGVALUETYPE`** by Windows constants: 1 REG_SZ · 2 REG_EXPAND_SZ · 3 REG_BINARY · 4 REG_DWORD · 7 REG_MULTI_SZ · 11 REG_QWORD. Confirmed: 1 and 4 (test 1.7), 2, 7 and 11 (test 5.1, 09.12.2026: Windows showed the values as ExpandString, MultiString and QWord). 3 is still an assumption. Reading them back with `EvalVar` `Registry`: see `variables.md` (a QWORD cannot be read, an expandable string comes unexpanded).

`OPTIONS` for SetRegValue: bit 1 = create the key if it is missing. **Confirmed (test 4.1, 09.12.2026):** with `OPTIONS` 1 a missing key (including a missing parent) is created and the value set; with `OPTIONS` 0 the action returns `FAILED` when the key is missing. `REGKEY`, `REGVALUENAME` and `VALUE` accept variables. `DeleteRegKey` removes a key together with its subkeys.

REG_MULTI_SZ data: `|` separates entries; per help `!|` → `!` and `!!` → `|` (looks swapped, **verify**).

```xml
<ACTION type="SetRegValue" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
<REGISTRY>2147483649</REGISTRY>
<REGKEY>Software\Vendor\Product</REGKEY>
<REGVALUENAME>Active</REGVALUENAME>
<VALUE>1</VALUE>
<REGVALUETYPE>4</REGVALUETYPE>
<OPTIONS>1</OPTIONS>
</DATA>
</ACTION>
```

„Registry-Schlüssel aus Datei importieren“ (import registry keys from file) is an editor function that generates individual create actions.
