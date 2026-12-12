# bMS variables for mobile, macOS and Linux devices

> **Status: 08.12.2026.** Everything here is **help** (baramundi documentation "bMS-Variablen", 2026 R1). Nothing has been run-tested. Variables for Windows devices: `bms-variables.md`.

**When this file matters.** A deploy script normally runs on a Windows client. As a **server-side action** it runs on the bMS server on behalf of a device, and the documentation names server-side actions for mobile (bMD) and Mac devices too. In those jobs the variables below are replaced. Whether Automation Studio scripts also run directly on macOS or Linux clients is **open**: ask the user, do not assume.

Syntax: `{Scope.Variable}`. Some names have a short alias.

## Mobile and macOS devices (all bMD and macOS jobs)

### Device
| Variable | Meaning |
|---|---|
| `{Machine.Name}` | Device name. Alias: `{Client}` |
| `{Machine.UDID}` | Unique device ID |
| `{Machine.EndpointGUID}` | GUID of the device in the database |
| `{Machine.Manufacturer}` / `{Machine.ModelName}` | Manufacturer and model |
| `{Machine.OS}` | Operating system. Alias: `{OSType}` |
| `{Machine.OSVersion}` | Operating system version. Alias: `{OSVersion}` |
| `{Machine.SerialNumber}` | Serial number (same as `{Machine.DeviceInformation.SerialNumber}`) |
| `{Machine.PrimaryMAC}` | MAC address. Aliases: `{PrimaryMAC}`, `{MAC-Address}` |
| `{Machine.PrimaryIP}` | IP address. Alias: `{PrimaryIP}` |
| `{Machine.User}` / `{Machine.Category}` | User name and user category |
| `{Machine.Owner}` | Company or private device |
| `{Machine.Comment}` | Comment |
| `{Machine.ComplianceState}` | `Unknown`, `Compliant`, `LightViolation`, `MediumViolation`, `SevereViolation`, `ComplianceInactive` |
| `{Machine.ConfiguredComplianceCheckCategory}` | `Active`, `Inactive`, `TemporarilyInactive` |
| `{Machine.PhoneNumber}` | Phone number (Android only) |
| `{Machine.SamsungSafeVersion}` | Samsung Safe version, if present |
| `{Machine.DeviceInformation.IsAppleSilicon}` | Apple Silicon CPU? |

### Registered user and group
| Variable | Meaning |
|---|---|
| `{RegisteredUser.Principalname}` | Fully qualified user name of the Exchange account. Alias: `{RegisteredUser}` |
| `{RegisteredUser.UserLogonName}` | Same without the domain part |
| `{RegisteredUser.Name}` / `.FirstName` / `.LastName` | Name, first name, last name |
| `{RegisteredUser.Mail}` / `.MailLocalPart` / `.MailDomain` | E-mail address, its local part, its domain |
| `{RegisteredUser.Domain}` | Domain |
| `{RegisteredUser.CommonName}` / `.DistinguishedName` / `.OrganizationalUnit` | Values from Active Directory |
| `{RegisteredUser.Comment}` | Comment |
| `{Group}` / `{Group.Domain}` / `{Group.GUID}` | Name, domain and GUID of the group |

## Additionally in server-side actions (bMD and Mac) and in Mac jobs

`{Company}` (read-only), `{Server}`, `{ServerHostname}`, `{DIP}`, `{JobDefinition.Name}`, `{JobDefinition.GUID}`, `{JobDefinition.Comment}`, `{JobInstance.Initiator}`, `{JobInstance.Guid}`.

Note the different job names: Windows jobs use `{Job.Name}` / `{Job.Initiator}`, these jobs use `{JobDefinition.…}` / `{JobInstance.…}`.

## Device information: `{Machine.DeviceInformation.<Name>}`

| Platform | `<Name>` |
|---|---|
| Android and iOS | `AvailableDeviceCapacity`, `DeviceCapacity`, `CellularTechnology` (none, GSM, CDMA, both), `IMEI`, `PhoneNumber`, `SerialNumber`, `SubscriberCarrierNetwork` |
| Android only | `AvailableDeviceRAM`, `TotalDeviceRAM`, `ProcessorCount`, `MinProcessorFrequency`, `MaxProcessorFrequency`, `CPU implementer`, `Resolution`, `ExternStorageAvailable`, `ExternStorageTotal`, `RemovableExternStorageAvailable`, `RemovableExternStorageTotal`, `Bluetooth`, `Camera`, `Camera Flash`, `GPS`, `NFC`, `WiFi`, `Telephony`, `FingerprintSensor`, `FaceAuthentication`, `EUICC` (eSIM), `Biometrics` (Unknown, Active, Inactive, NotAvailable), `SerialNumberAlternative`, `IMEI2`, `PhoneNumber2`, `SubscriberCarrierNetwork2` |
| iOS only | `DeviceName`, `Model`, `ModelName`, `ProductName`, `OSVersion`, `BuildVersion`, `ModemFirmwareVersion`, `UDID`, `MEID`, `ICCID`, `EASDeviceIdentifier`, `BatteryLevel` (%), `WiFiMAC`, `BluetoothMAC`, `EthernetMACs`, `CarrierSettingsVersion`, `CurrentCarrierNetwork`, `CurrentMCC`, `CurrentMNC`, `SubscriberMCC`, `SubscriberMNC`, `IsRoaming`, `DataRoamingEnabled`, `VoiceRoamingEnabled`, `PersonalHotspotEnabled`, `IsSupervised`, `IsActivationLockEnabled`, `IsMDMLostModeEnabled`, `IsDeviceLocatorServiceEnabled`, `IsDoNotDisturbInEffect`, `IsCloudBackupEnabled`, `LastCloudBackupDate`, `iTunesStoreAccountHash`, `iTunesStoreAccountIsActive`, `Languages`, `Locales` (first entry = active one), `MaximumResidentUsers` (Shared iPad) |

### Per SIM card (iOS)

Pattern: `{IOSDevice.DeviceInformation.SIM2|IMEI}`. Prefix `Machine.DeviceInformation`, `MobileDevice.DeviceInformation` or `IOSDevice.DeviceInformation`, then `.SIM1|`, `.SIM2|` or `.SIM3|`, then one of: `CarrierSettingsVersion`, `CurrentCarrierNetwork`, `CurrentMCC`, `ICCID`, `IMEI`, `MEID`, `EID`, `PhoneNumber`, `Label`, `LabelID`, `IsDataPreferred`, `IsVoicePreferred`, `IsRoaming`, `VoiceRoamingEnabled`, `SubscriberCarrierNetwork`, `SubscriberMCC`, `SubscriberMNC`.

### Accessibility (iOS): `{Machine.AccessibilitySettings.<Name>}`

`BoldTextEnabled`, `IncreaseContrastEnabled`, `ReduceMotionEnabled`, `ReduceTransparencyEnabled`, `VoiceOverEnabled`, `ZoomEnabled`, `TextSize` (0 to 10).

## Local administrative account

`{localadmin.username}`, `{localadmin.passwort}` (spelled like this): usable in custom commands. The second one is a secret: never log it.

## Linux devices

`{Client}` (host name, or the primary IP if there is no host name), `{Machine}` (alias), `{PrimaryIP}`, `{PrimaryMAC}`, `{ClientAddress}`, `{Client:IP}`, `{Client:MAC}`, `{Client:DisplayName}`, `{Client:GUID}`.

## Only in enrollment e-mails (not for scripts)

`{Machine.EnrollmentCode}`, `{Machine.EnrollmentLink}`, `{Machine.EnrollmentLinkMail}`, `{Machine.EnrollmentLinkAgent}`, `{Machine.EnrollmentServer}`, `{Machine.EnrollmentToken}`, `{Machine.RootCaDownloadUrl}`, `{Machine.AttachEnrollmentBinary}`, `{internetInstallCommand}`, `{OfficialBMADownloadDE}`.

## Notes for the checker

- Some names contain a space (`Camera Flash`, `CPU implementer`), a hyphen (`MAC-Address`), a colon (`Client:IP`) or a pipe (`SIM2|IMEI`). The variable pattern must accept them.
- These names count as known only when the script targets a mobile, macOS or Linux device. In a Windows client script they are most likely typos or stay as literal text.
