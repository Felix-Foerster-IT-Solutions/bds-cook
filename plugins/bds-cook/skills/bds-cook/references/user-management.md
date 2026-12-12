# Section: User management („Benutzermanagement“)

> **Status:** XML structure **confirmed** by Felix Förster // IT Solutions' export `examples/Gesamt.bds` (08.12.2026, 2026 R1). Meanings from the baramundi help. Numeric values of bitmasks and selection lists are, where marked, **assumption** until tested. Common attributes, conditions and variable syntax see `base-structure.md`.

| Action | `type` | Elements |
|---|---|---|
| Create user | `CreateUser` | `TARGET`, `ACCOUNT`, `NAME` (full name), `HOMEDIR`, `PASSWORD`, `LOGONSCRIPT`, `COMMENT`, `OPTIONS` |
| Delete user | `DeleteUser` | `TARGET`, `ACCOUNT`, `OPTIONS` |
| Create user group | `CreateGroup` | `TARGET`, `NAME`, `COMMENT`, `OPTIONS` |
| Delete user group | `DeleteGroup` | `TARGET`, `GROUP`, `OPTIONS` |
| Add user to group | `AddUserToGroup` | `TARGET`, `ACCOUNT`, `GROUP`, `OPTIONS` |
| Remove user from group | `RemoveUserFromGroup` | `TARGET`, `ACCOUNT`, `GROUP`, `OPTIONS` |

**`TARGET`**: local = `\\{Client}` (computer name with `\\`), domain = domain name (e.g. `company.local`).
**`OPTIONS` bit 1 = local** (confirmed by comparing local/domain for all actions). Further bits:
- DeleteUser (dialog „Windows Benutzer löschen“, screenshot 08.12.2026): `OPTIONS` 7 shows type „Lokaler Benutzer“ plus both checkboxes ticked: „Lokales Benutzerprofil löschen“ and „Fehler, wenn Benutzer nicht existiert“. So bits 2 and 4 are these two. **Confirmed (test 1.8, 08.12.2026):** bit 4 = delete local profile (`OPTIONS` 7 failed on an account without profile, `OPTIONS` 3 then deleted it). Bit 2 = error if the user does not exist (by elimination; `OPTIONS` 1 on the already deleted account returned `SUCCESS`, consistent with bit 2 off). **Domain export (08.12.2026):** `OPTIONS` 2 with only „Fehler, wenn Benutzer nicht existiert“ ticked (profile box greyed out for domain users) confirms bit 2. Local default: `OPTIONS` 3; for accounts that have logged on and whose profile should go: 7.
- CreateGroup: local 3, domain 2 → bit 2 **open**.
- DeleteGroup (export 08.12.2026): local 3, domain 2. **Confirmed by run (test 5.1, 09.12.2026):** deleting a group that does not exist returns `FAILED` with `OPTIONS` 1 and `SUCCESS` with `OPTIONS` 3. So bit 2 = **no** error if the group does not exist, the other way round than bit 2 of DeleteUser. The dialog „Gruppe löschen“ confirms it (screenshot 09.12.2026, `OPTIONS` 3): type „Lokale Gruppe“, „Domäne / Server“, „Gruppe“ and the ticked checkbox „Kein Fehler, wenn Gruppe nicht existiert“. Plan name: `no-error-if-missing`. Never delete built-in groups (Administratoren/Administrators, Benutzer/Users, Domain Admins …); the checker flags this as an error.
- CreateUser: local 19 (1+2+16), domain 28 (4+8+16), see below. **Test 1.8:** with `OPTIONS` 19 the new local account had `UserFlags` 0x800201 (normal account, logon script flag, **password expired**) → one of the bits 2/16 = "user must change password at next logon" (resolved below). Dialog screenshot of that action (08.12.2026): ticked are „bMS Variablen im Passwort ersetzen“ and „Benutzer muss Passwort bei der nächsten Anmeldung ändern“; not ticked: „Benutzer kann das Passwort nicht ändern“, „Das Passwort ist zeitlich nicht beschränkt“. **Confirmed by export (08.12.2026):** a local CreateUser with only „Benutzer muss Passwort bei der nächsten Anmeldung ändern“ ticked has `OPTIONS` 3, so **bit 2 = user must change password at next logon** and **bit 16 = replace bMS variables in the password**. Domain 28 (4+8+16) suggests bits 4/8 are „Benutzer kann das Passwort nicht ändern“ / „Das Passwort ist zeitlich nicht beschränkt“ (**assumption**, order open).

**(test 1.7, 08.12.2026):** CreateUser with empty `PASSWORD` fails when the password policy applies („… entspricht nicht den Anforderungen der Kennwortrichtlinien … (code = 2245)“). CreateGroup local (`OPTIONS` 3, `TARGET` `\\{Client}`) → `SUCCESS`. Error texts carry Windows codes: 1387 member does not exist, 2221 user not found. Rerun with a password entered in the dialog: CreateUser local (`OPTIONS` 19), AddUserToGroup and RemoveUserFromGroup (`OPTIONS` 1) → `SUCCESS`. DeleteUser `OPTIONS` 7 → `FAILED` with „Fehler beim Löschen des Benutzerprofils … (code = 2)“: the account never logged on, so it had no profile. So one of the bits 2/4 = also delete the profile, and that part fails when no profile exists. **The account itself was NOT deleted** (still listed in „Lokale Benutzer und Gruppen“): the failing profile part aborts the whole action. Rule: for accounts that may never have logged on, do not set the profile option (bit 4, confirmed in test 1.8, so `OPTIONS` 3 for local). If the profile option is needed, check afterwards that the account is gone.
**Variables in the fields (confirmed, test 5.1, 09.12.2026):** CreateGroup `NAME`, CreateUser `ACCOUNT`, AddUserToGroup `ACCOUNT` and `GROUP` accept `{Variable}`; group, account and membership existed afterwards under the names from the variables.
**`PASSWORD`** is encrypted in the export (32 characters a–p). The skill cannot produce an encrypted password: leave the password empty or use a password variable and ask the user to enter it in the Studio. Suppress logging for the step.

```xml
<ACTION type="AddUserToGroup" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
<TARGET>\\{Client}</TARGET>
<ACCOUNT>Mustermann</ACCOUNT>
<GROUP>Administratoren</GROUP>
<OPTIONS>1</OPTIONS>
</DATA>
</ACTION>
```

Group names are language-dependent (e.g. „Administratoren“ vs. "Administrators"); per help SIDs work too.
