# bConnect from a deploy script

bConnect is the REST interface of the baramundi Management Suite. Source: the OpenAPI descriptions (bConnect API **2.0**) of a bMS server, supplied 12.12.2026; baramundi publishes no official reference for it. Status **API description**; marked **confirmed (test 8.1, 12.12.2026)** where a server-side action ran the call (2026 R2). The full list of operations is in `bconnect-operations.md` (read only the module you need).

No building block talks to bConnect, so this is a case for an embedded PowerShell step (rule 12: a REST call with JSON is what no block can do). Usually the script runs as a **server-side action** (`server-side.md`), because the server can reach its own API and nobody has to give a client network access to it.

## Basics

- **URL:** `<BaseUrl>/<module>/v2.0/<resource>` with BaseUrl like `https://<server>/bconnect` (confirmed: https, port 443, path `/bconnect`); modules: `activedirectory`, `assets`, `compliance`, `defensecontrol`, `endpoints`, `jobs`, `operatingsystems`, `servermanagement`, `software`, `universaldynamicgroups`, `updatemanagement`, `variables`. Never write a real host name into a shared script.
- **Auth, API key (confirmed):** header `X-API-KEY: <key>`. Keys are managed in the server (`servermanagement/v2.0/ApiKeys`, with security profiles and expiry). The OpenAPI files only describe HTTP Basic (user and password), which also exists.
- **Where URL and key come from:** SSA jobs have **no job parameters**. A tried pattern is a variable pair at the logical group, read as `{Group.bMS.bConnect-BaseUrl}` and `{Group.bMS.bConnect-API-Key}` (any names work). Check both before use: empty, or still literal (`contains Group.bMS.` = not defined for this device, test 8.1), end with an error message that names the variable. Never put the key into the script, and switch logging off for steps that use it.
- **Lists are paged:** answer `{ currentPage, pageSize, totalPages, totalItems, hasPreviousPage, hasNextPage, data: [...] }`. `Page` starts at 0, `PageSize` default 20, at most 1000. Loop while `hasNextPage` (fields confirmed).
- **Filters:** exact filters per resource (`HostName`, `DisplayName`, `Name` …, see the index), `SearchQuery` for a contains-search over the searchable fields, `OrderBy` as `displayName asc`.
- **Changes** with `PATCH` use JSON Patch (`Content-Type: application/json-patch+json`, body `[{"op":"replace","path":"/Value","value":"…"}]`). Creating uses `POST` with JSON; ids are GUIDs.
- **Errors** come as Problem Details (`type`, `title`, `status`, `detail`); an unknown id gives HTTP 404 (confirmed). In PowerShell `Invoke-RestMethod` throws; catch it and `exit` with a code the step's `RETURNCODES` treats as failure.
- **PowerShell module:** baramundi offers `bConnectV2` in the PowerShell Gallery; the index names its function for each operation (e.g. `New-bCJobsJobInstance`). Installing a module on the server is the admin's decision; the plain `Invoke-RestMethod` below needs nothing.

## Frequent tasks

| Task | Calls |
|---|---|
| find a device by host name | `GET endpoints/v2.0/Endpoints?HostName=<name>` → `data[0].id`; in an SSA `{Client}` is the target's host name (confirmed) |
| find a job by name | `GET jobs/v2.0/JobDefinitions?Name=<name>` → `data[0].id` |
| assign a job to a device (and start it) | `POST jobs/v2.0/JobInstances` body `{"jobDefinitionId":"…","endpointId":"…","startIfAlreadyAssigned":true}` |
| start / stop an assigned job | `POST jobs/v2.0/JobInstances/{id}/Start`, `/Stop` |
| job state of a device (confirmed) | `GET jobs/v2.0/Endpoints/{endpointId}/JobInstances` → `state` (`Queued`, `Running`, `FinishedSuccessfully`, `FinishedWithError` …) |
| assign a job to a group | `POST jobs/v2.0/StaticGroups/{id}/AssignJobDefinition` (also `LogicalGroups`, `DynamicGroups`, `UniversalDynamicGroups`) |
| read or set a custom variable of a device | `GET variables/v2.0/Endpoints/{endpointId}/VariableInstances?Name=<name>`, then `PATCH variables/v2.0/VariableInstances/{id}` with `/Value` |
| installed software of a device | `GET software/v2.0/WindowsEndpoints/{endpointId}/InstalledWindowsSoftware` |

## Embedded PowerShell pattern

URL and key come from group variables as single-quoted here-strings (`standards.md`); the script checks them first.

```powershell
# Why embedded: REST call to bConnect, no building block can do this
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$base = @'
{Group.bMS.bConnect-BaseUrl}
'@
$key = @'
{Group.bMS.bConnect-API-Key}
'@
$base = $base.Trim().TrimEnd('/'); $key = $key.Trim()
if ($base -eq '' -or $key -eq '' -or ($base + $key) -like '*Group.bMS.*') { exit 4 }   # variable missing at the group
$auth = @{ 'X-API-KEY' = $key }
function Get-Bc($path) { Invoke-RestMethod -Uri "$base/$path" -Headers $auth -Method Get }
try {
    $host1 = [uri]::EscapeDataString('{Client}')                # SSA: the target device
    $ep = (Get-Bc "endpoints/v2.0/Endpoints?HostName=$host1").data | Select-Object -First 1
    if (-not $ep) { exit 2 }                                   # device not found
    $job = [uri]::EscapeDataString('{JobName}')                 # SetVar JobName in SETUP
    $jd = (Get-Bc "jobs/v2.0/JobDefinitions?Name=$job").data | Select-Object -First 1
    if (-not $jd) { exit 3 }                                   # job not found
    $body = @{ jobDefinitionId = $jd.id; endpointId = $ep.id; startIfAlreadyAssigned = $true } | ConvertTo-Json
    Invoke-RestMethod -Uri "$base/jobs/v2.0/JobInstances" -Headers $auth -Method Post -ContentType 'application/json' -Body $body | Out-Null
    exit 0
} catch { exit 1 }
```

Checks for this pattern: `RETURNCODES` 0 only, and a message per exit code after the step (4 = URL or key missing at the group); switch `logging_enabled` off for the step (the key is in the script text after replacement); names that can contain an apostrophe (job names) also belong in a here-string. If the server's certificate is self-signed, `Invoke-RestMethod` fails in Windows PowerShell 5.1; the fix (trusting the certificate on the server) is the admin's job, never switch certificate checks off in the script.
