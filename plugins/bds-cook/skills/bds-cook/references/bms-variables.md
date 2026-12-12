# bMS variables (built in)

> **Status: 08.12.2026.** Source marking as in `base-structure.md`. Everything here is **help** (baramundi documentation "bMS-Variablen", 2026 R1) unless marked otherwise. Run test: see section "Run test 1.7" at the end.

baramundi provides these variables without any `SetVar`. Read them as `{Name}`; names are case-insensitive. Prefer them over reading the same facts via registry, WMI or PowerShell.

At script start the values come from the job. When debugging in the Studio they come from `Install.ini`, if such a file exists (see `base-structure.md`).

## Windows devices (client-side deploy scripts)

### Server and paths
| Variable | Meaning |
|---|---|
| `{Server}` | Management server as the client sees it (IP, host name or FQDN) |
| `{ServerHostname}` | Host name of the management server |
| `{PrimaryServer}` | Name of the primary management server |
| `{ServerKey}` | Public key of the server's TLS certificate |
| `{DIP}` | Full path to the distribution point (DIP), from the client's point of view |
| `{GroupDIPs}` | List of DIPs of the client's logical group |
| `{BMSPath}` | Installation folder of the bMS. Aliases: `{BaramundiPath}`, `{BDPPath}` |
| `{BMAPath}` | Installation folder of the agent on the client |
| `{BPMFolder}` | Full path of the patch data |
| `{LocalBMCPath}` | Local installation path of the Management Center. Alias: `{LocalEMSCCPath}` |

### Device
| Variable | Meaning |
|---|---|
| `{Client}` | Host name of the client. Alias: `{Machine}` |
| `{Domain}` | Domain of the client |
| `{Group}` | Logical group of the client |
| `{OSType}` | Operating system, see value list below |
| `{Architecture}` | Hardware architecture, `x86` or `x64`. Alias: `{Arch}` |
| `{LCID}` | System language as Locale Identifier. Alias: `{LangID}` |
| `{UserLCID}` | Language of the current user (may differ from the system language) |
| `{PrimaryIP}` | Primary IP address. Alias: `{Client:IP}` |
| `{PrimaryMAC}` | Primary MAC address |
| `{Manufacturer}` | Manufacturer, read from the registry, as shown on the device overview |
| `{Modelname}` | Model name, read from the registry, as shown on the device overview |
| `{UUID}` | UUID of the client |
| `{GUIDClient}` | GUID of the client in the bMS |

### User and company
| Variable | Meaning |
|---|---|
| `{Username}` | User currently logged on |
| `{RegisteredUser}` | User registered at the client |
| `{Company}` | Company name from the licence. Read-only; a custom variable of the same name is ignored |

### Job and application
| Variable | Meaning |
|---|---|
| `{Job.Name}` | Name of the current job. **Seen (test 5.2, job):** an automatically named job gives `Install software '<application> <version>' (<date> <time>)` |
| `{Job.Creator}` | User who created the job |
| `{Job.Initiator}` | User who started the job |
| `{GUIDJob}` | GUID of the job |
| `{Mode}` | `Install` or `Deinstall`, depending on what is running |
| `{Software.Name}` / `{Software.Version}` / `{Software.Vendor}` | Name, version and vendor of the application |
| `{InstallEngineFile}` | Installation mechanism. Alias: `{Script}` |
| `{InstallTargetPath}` | Target folder |
| `{License}` | Licence key. Alias: `{Licence}` |
| `{ResponseFile}` | Name of the response file during installation |
| `{ScanResult}` | Result of the last patch scan |

### Only in special contexts
Do not use these in normal deploy scripts; outside their context they are not filled.

- **Operating system installation:** `{InstallUserName}`, `{InstallUserPassword}`, `{InstallUserAccount}`, `{AdminUserName}`, `{AdminUserPassword}`, `{AdminUserAccount}`, `{UnattendedFile}`, `{UniqueClientDirectory}`, `{OSTargetDrive}`, `{Job.OSInstall.PathClient}`.
- **Agent installation:** `{ServerPort}`, `{ClientPort}`, `{AgentOptions}`.

### Do not use
- `{CDROM}`: must not be used inside bDS files.
- `{KitsServer}`, `{Depot}`: deprecated aliases of `{DIP}`. Replace with `{DIP}` when modifying a script.

## Server-side actions (Windows)

In jobs with server-side actions the documentation lists these in addition to the common names above (`{Server}`, `{ServerHostname}`, `{ServerKey}`, `{Company}`, `{Client}`, `{Machine}`, `{PrimaryIP}`, `{PrimaryMAC}`, `{Group}`, `{Domain}`, `{RegisteredUser}`, `{OSType}`, `{Architecture}`, `{LCID}`, `{Job.*}`, `{BPMFolder}`, `{ScanResult}`, `{DIP}`, `{BMSPath}`):

| Variable | Meaning |
|---|---|
| `{BMSVersion}` | Version of the bMS |
| `{ClientAddress}` | Alias of `{PrimaryIP}` |
| `{Client:MAC}` | Alias of `{PrimaryMAC}` |
| `{Client:DisplayName}` | Display name of the client in the bMS |
| `{Client:GUID}` | GUID of the client in the bMS |
| `{Client:CommunicationMode}` | Preferred communication mode: `Dynamic`, `LAN`, `Internet` |
| `{Client:LastChannel}` | Communication mode used last: `LAN`, `Internet` |
| `{Client:EntraIdDeviceId}` | Device ID from Entra ID |
| `{Machine.Profile}` | Hardware profile |
| `{Machine.GroupName}` | Name of the logical group |
| `{Machine.PrimaryIP}` / `{Machine.PrimaryMAC}` / `{Machine.LogicalMAC}` | IP address, MAC address, logical MAC address |
| `{Machine.OSType}` / `{Machine.OSVersion}` | Operating system and its version |
| `{Machine.IEVersion}` | Internet Explorer version |
| `{Machine.Memory}` | Available memory |
| `{Machine.CPUDesc}` / `{Machine.CPUType}` / `{Machine.CPUSpeed}` | CPU name, type and speed |
| `{Machine.CPUCountPhysical}` | Number of physical processors |
| `{Machine.CPUCountTotalCores}` | Number of physical cores |
| `{Machine.CPUCountLogical}` | Number of available cores, physical and virtual |
| `{Machine.DriveCSize}` / `{Machine.DriveCFree}` | Size and free space of drive C in MB. Same for D and E |

The documentation lists the `{Machine.…}` and `{Client:…}` names only for server-side actions, but they **were filled** in a client-side run (test 1.7, see below).

## Values of `{OSType}`

| Value | Operating system |
|---|---|
| `Win11_x64` | Windows 11 |
| `Win10`, `Win10_x64` | Windows 10 (32/64 bit) |
| `Win8`, `Win8_x64` | Windows 8 |
| `Win7`, `Win7_x64` | Windows 7 |
| `Vista`, `Vista_x64` | Windows Vista |
| `XP`, `XP_x64` | Windows XP |
| `W2000` | Windows 2000 |
| `W2022_x64` | Windows Server 2022 |
| `W2019_x64` | Windows Server 2019 |
| `W2016_x64` | Windows Server 2016 |
| `W2012_x64` | Windows Server 2012 |
| `W2008R2_x64` | Windows Server 2008 R2 |
| `W2008` | Windows Server 2008 |
| `W2003`, `W2003_x64` | Windows Server 2003 |
| `AppleOsx` | macOS 10.10 |

The documentation gives no value for Windows Server 2012 R2 and Windows Server 2025 (**open**). For a 64-bit check use `{Architecture}` rather than parsing `{OSType}`.

## Environment variables

Windows environment variables are read as `{%NAME%}`, e.g. `{%computername%}`.
`{%processor_architecture%}` always returns `x86`, because the calling application is 32-bit. Use `{Architecture}` instead.

## Job parameters

Values typed in when a job is created are read as `{JobParam.Name}`. They are defined at the application in the Management Center, not in the script: see `job-parameters.md`.

## Custom variables

User-defined variables are created in the Management Center under „Konfiguration > Variablen“.

## Other platforms

Variables for mobile, macOS and Linux devices (relevant for server-side actions on behalf of such devices): see `bms-variables-other-platforms.md`. Whether Automation Studio scripts run directly on macOS or Linux clients is open.

## Review rules

- A name that is not in this file and not set in the script stays as literal text at runtime: check for typos.
- `{InstallUserPassword}`, `{AdminUserPassword}`: never log (`logging_enabled="0"`), never write to a file.
- Deprecated names (`{KitsServer}`, `{Depot}`) and `{CDROM}`: report as risk.
- `{%processor_architecture%}` used to detect 64 bit: report as risk, suggest `{Architecture}`.

## Run test 1.7 (08.12.2026, Studio F5 on a managed Windows 11 client, values from `Install.ini`)

**Filled:** `Server`, `ServerHostname`, `DIP`, `BMSPath`, `BMAPath`, `BMSVersion`, `Client`, `Domain`, `Group`, `OSType` (e.g. `Win11_x64`), `Architecture` (`x64`), `LCID`, `UserLCID` (`1031`), `PrimaryIP`, `PrimaryMAC` (format `00:50:56:…`), `Manufacturer`, `Modelname`, `Username` (UPN form), `RegisteredUser` (may be empty), `Company`, `Job.Name`, `Job.Creator`, `Job.Initiator`, `Mode` (`Install`), `Machine.OSVersion`, `Machine.Memory` (MB), `Machine.CPUDesc`, `Machine.DriveCFree` (MB), `Client:DisplayName`, `Client:GUID`, `Client:CommunicationMode`.
**Filled, not in the documentation:** `{FirmwareType}` (`UEFI`), `{Machine.OSDisplayVersion}` (e.g. `25H2`), `{BMAVersion}` (agent version, e.g. `26.1.161.0`).
**Not filled (stayed literal):** `PrimaryServer`, `UUID`, `GUIDClient`, `GUIDJob`, and the guesses `SecureBoot`, `Machine.SecureBoot`, `OSDisplayVersion`, `DisplayVersion`, `AgentVersion`. No Secure Boot variable found; read it with PowerShell `Confirm-SecureBootUEFI`.
Caveat: under F5 the values come from the client's `Install.ini`. In a real job the set may differ (especially `GUIDJob`, `UUID`, `GUIDClient`): **to confirm as a job**.

## Run test 1.8 (08.12.2026, Studio F5)

Same result as test 1.7 for every name, so the list above stands. Additionally: `{Job.Name}` and `{Job.Creator}` show `***` under F5, `{Job.Initiator}` the logged-on Studio user, `{Mode}` = `Install`, `{RegisteredUser}` empty. The Studio has its own tab „BMS Variablen“ next to „Laufzeitvariablen“, which shows these values during debugging. **As a job (test 1.8, 08.12.2026):** all names that were filled under F5 were filled in the job too. Differences: `{DIP}` is the UNC path of the DIP share in the job (under F5 it showed a local download folder), `{Job.Name}` = the job name (e.g. „Install software '<package>' (<date>)“), `{Job.Creator}` and `{Job.Initiator}` = the console user. Still **not filled as a job**: `{PrimaryServer}`, `{UUID}`, `{GUIDClient}`, `{GUIDJob}` and all Secure Boot guesses: do not use them. Embedded PowerShell runs as the computer account (`<HOST>$`, i.e. System).

## To test in the Studio

1. Run the sample above as a real job and compare with the F5 result.
