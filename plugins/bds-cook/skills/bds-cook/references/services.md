# Section: Services („Dienste steuern“)

> **Status:** XML structure **confirmed** by Felix Förster // IT Solutions' export `examples/Gesamt.bds` (08.12.2026, 2026 R1). Meanings from the baramundi help. Numeric values of bitmasks and selection lists are, where marked, **assumption** until tested. Common attributes, conditions and variable syntax see `base-structure.md`.

| Action | `type` | `TYPE` | Elements |
|---|---|---|---|
| Start service | `StartService` | 48 | `TYPE`, `SERVICENAME`, `OPTIONS` |
| Stop service | `StopService` | 49 | `TYPE`, `SERVICENAME`, `OPTIONS` |
| Delete service | `DeleteService` | 50 | `TYPE`, `SERVICENAME`, `OPTIONS` |

`TYPE` is fixed per action, always write it. `OPTIONS` bit 1 = „Auf Beendigung der Dienstfunktion warten“ (wait until the service function finishes), confirmed by dialog screenshots for 0 and 1 on all three actions (08.12.2026). Bit 2 (value 2) = **no** error if the service does not exist: it clears the checkbox „Fehler, wenn Dienst nicht existiert“, which is ticked when bit 2 is 0 (confirmed by re-export after unticking, 08.12.2026). So: 0 = no wait + error · 1 = wait + error · 2 = no wait + no error · 3 = wait + no error. Recommendation: `1` normally; `3` when a missing service is acceptable (e.g. stop/delete during uninstall).
**Confirmed (test 1.7, 08.12.2026):** StopService / StartService `Spooler` with `OPTIONS` 1 → status Stopped / Running; DeleteService removed a service created with `sc.exe`. `SERVICENAME` probably the internal service name. **Confirmed (test 4.1, 09.12.2026):** `SERVICENAME` accepts a variable (`{ServiceName}`); stop and start with `OPTIONS` 1 had the service in the expected state directly afterwards.
**Confirmed (test 5.1, 09.12.2026):** stopping a service that is already stopped and starting a service that is already running both return `SUCCESS`. No state check is needed before the action.

```xml
<ACTION type="StopService" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
<TYPE>49</TYPE>
<SERVICENAME>Spooler</SERVICENAME>
<OPTIONS>1</OPTIONS>
</DATA>
</ACTION>
```
