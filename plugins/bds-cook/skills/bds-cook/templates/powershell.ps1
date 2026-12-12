#+-----------------------------------------------------------------------------+
#|   [[Company]]    |                        [[Title]]                         |
#|-----------------------------------------------------------------------------|
#| Author :             [[First Name]] [[Last Name]]                           |
#| Last modified :      [[Date]]                                               |
#| Last modified by :   [[First Name]] [[Last Name]]                           |
#| Version :            [[Version]]                                            |
#|-----------------------------------------------------------------------------|
#|                                                                             |
#| Description:                                                                |
#| [[Description]]                                                             |
#|                                                                             |
#| Why embedded:                                                               |
#| [[Why Embedded]]                                                            |
#|                                                                             |
#|                                                                             |
#| Log: %ProgramData%\baramundi\Logs\<LogFolder>\<LogName>.log                 |
#|                                                                             |
#| Exit codes:                                                                 |
#|   0  = success                                                              |
#|   99 = unhandled script error                                               |
#|                                                                             |
#| Changelog:                                                                  |
#| - [[Version]]: initial development                                          |
#|                                                                             |
#|                                                                             |
#|                                                                             |
#+-----------------------------------------------------------------------------+

$ErrorActionPreference = 'Stop'
$ProgressPreference    = 'SilentlyContinue'
trap { try { Write-Log "ERROR  - Unhandled error: $_" } catch {}; exit 99 }

############################################################################################

#region variables (baramundi)
$ = '{_}'
$ = '{_}'
$ = '{_}'
#endregion

#region variables (script)
$logDir  = "$env:ProgramData\baramundi\Logs\<LogFolder>"
$logFile = "$logDir\<LogName>.log"
#endregion

############################################################################################

#region functions
# Never pass secrets (passwords, keys) to Write-Log
function Write-Log ($Message) {
    Add-Content -Path $logFile -Value "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') - $Message" -Encoding UTF8
}
#endregion

New-Item -Path $logDir -ItemType Directory -Force | Out-Null
Write-Log "===== Script started on $env:COMPUTERNAME ====="

############################################################################################

# Script Area

############################################################################################

Write-Log "===== Script finished ====="
exit 0