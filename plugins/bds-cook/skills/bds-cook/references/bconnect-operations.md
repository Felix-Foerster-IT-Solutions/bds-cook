---
name: bconnect-operations
description: Index of all bConnect v2.0 operations by module (method, path, query parameters, PowerShell function)
---

# bConnect v2.0 operation index

Generated from the OpenAPI descriptions (bConnect API 2.0) of a baramundi Management Suite server, as of 12.12.2026. Base URL per module: `https://<server>/bconnect/<module>`, then the path below. Not tested from a deploy script. `Page` is zero-based, `PageSize` default 20, at most 1000. Read only the module you need.

## Server Management API (`servermanagement`)

- `GET /v2.0/ApiKeys` · `Get-bCServermanagementApiKeys`
- `GET /v2.0/CloudConnectors` · `Get-bCServermanagementCloudConnectors`
- `GET /v2.0/Dips` · `Get-bCServermanagementDipStatus`
- `POST /v2.0/Dips/SimulateMSWCleanup` · `Invoke-bCServermanagementSimulateMSWCleanup`
- `POST /v2.0/Dips/MSWCleanup` · `Invoke-bCServermanagementMSWCleanup`
- `GET /v2.0/DownloadJobs` · filters Name, StateValue, LastExecution · `Get-bCServermanagementDownloadJobs`
- `GET /v2.0/DownloadJobs/{id}` · `Get-bCServermanagementDownloadJob`
- `GET /v2.0/Gateway` · `Get-bCServermanagementGateway`
- `GET /v2.0/ManagementServer` · `Get-bCServermanagementManagementServer`
- `POST /v2.0/Restart` · filters utcScheduleRestartTime · `Restart-bCServermanagementBaramundiManagementServer`
- `POST /v2.0/CancelScheduledRestart` · `Stop-bCServermanagementScheduledRestartBaramundiManagementServer`
- `GET /v2.0/Microservices` · `Get-bCServermanagementMicroservices`
- `GET /v2.0/Microservices/{id}` · `Get-bCServermanagementMicroservice`
- `POST /v2.0/Microservices/{id}/Start` · `Start-bCServermanagementMicroservice`
- `POST /v2.0/Microservices/{id}/Stop` · `Stop-bCServermanagementMicroservice`
- `POST /v2.0/Microservices/{id}/Restart` · `Restart-bCServermanagementMicroservice`
- `GET /v2.0/Objects/{id}/Rights` · `Get-bCServermanagementAccessRights`
- `PATCH /v2.0/Objects/{id}` (JSON Patch) · `Update-bCServermanagementObjectPermission`
- `GET /v2.0/PxeRelays` · `Get-bCServermanagementPxeRelays`
- `GET /v2.0/SecurityGroups` · filters Name · `Get-bCServermanagementSecurityGroups`
- `POST /v2.0/SecurityGroups` · `New-bCServermanagementSecurityGroup`
- `GET /v2.0/SecurityGroups/{id}` · `Get-bCServermanagementSecurityGroup`
- `DELETE /v2.0/SecurityGroups/{id}` · `Remove-bCServermanagementSecurityGroup`
- `PATCH /v2.0/SecurityGroups/{id}` (JSON Patch) · `Update-bCServermanagementSecurityGroup`
- `GET /v2.0/SecurityProfiles` · filters Name · `Get-bCServermanagementSecurityProfiles`
- `POST /v2.0/SecurityProfiles` · `New-bCServermanagementSecurityProfile`
- `GET /v2.0/SecurityProfiles/{id}` · `Get-bCServermanagementSecurityProfile`
- `DELETE /v2.0/SecurityProfiles/{id}` · `Remove-bCServermanagementSecurityProfile`
- `PATCH /v2.0/SecurityProfiles/{id}` (JSON Patch) · `Update-bCServermanagementSecurityProfile`
- `GET /v2.0/VpnAppliance` · `Get-bCServermanagementVpnAppliance`

## Jobs API (`jobs`)

- `GET /v2.0/Folders` · filters Name · `Get-bCJobsFolders`
- `POST /v2.0/Folders` · `New-bCJobsFolder`
- `GET /v2.0/Folders/{id}` · `Get-bCJobsFolder`
- `PATCH /v2.0/Folders/{id}` (JSON Patch) · `Update-bCJobsFolder`
- `DELETE /v2.0/Folders/{id}` · `Remove-bCJobsFolder`
- `GET /v2.0/Folders/{folderId}/Folders` · filters Name, includeSubfolders · `Get-bCJobsFoldersByFolderId`
- `GET /v2.0/JobDefinitions` · filters Name · `Get-bCJobsJobDefinitions`
- `GET /v2.0/JobDefinitions/{id}` · `Get-bCJobsJobDefinition`
- `GET /v2.0/Folders/{folderId}/JobDefinitions` · filters Name, includeSubfolders · `Get-bCJobsJobDefinitionsByFolderId`
- `POST /v2.0/JobInstances` · `New-bCJobsJobInstance`
- `GET /v2.0/JobInstances` · filters EndpointType, LastAction · `Get-bCJobsJobInstances`
- `GET /v2.0/JobInstances/{id}` · `Get-bCJobsJobInstance`
- `DELETE /v2.0/JobInstances/{id}` · `Remove-bCJobsJobInstance`
- `POST /v2.0/JobInstances/{id}/Start` · `Start-bCJobsJobInstance`
- `POST /v2.0/JobInstances/{id}/Stop` · `Stop-bCJobsJobInstance`
- `POST /v2.0/JobInstances/{id}/Resume` · `Resume-bCJobsJobInstance`
- `GET /v2.0/JobDefinitions/{jobDefinitionId}/JobInstances` · filters EndpointType, LastAction · `Get-bCJobsJobInstancesByJobDefinitionId`
- `GET /v2.0/Endpoints/{endpointId}/JobInstances` · filters LastAction · `Get-bCJobsJobInstancesByEndpointId`
- `GET /v2.0/LogicalGroups/{logicalGroupId}/JobInstances` · filters JobDefinitionId, LastAction, includeSubfolders · `Get-bCJobsJobInstancesByLogicalGroupId`
- `POST /v2.0/LogicalGroups/{logicalGroupId}/AssignJobDefinition` · `Invoke-bCJobsAssignJobDefinitionToLogicalGroup`
- `GET /v2.0/StaticGroups/{staticGroupId}/JobInstances` · filters JobDefinitionId, LastAction · `Get-bCJobsJobInstancesByStaticGroupId`
- `POST /v2.0/StaticGroups/{staticGroupId}/AssignJobDefinition` · `Invoke-bCJobsAssignJobDefinitionToStaticGroup`
- `GET /v2.0/DynamicGroups/{dynamicGroupId}/JobInstances` · filters JobDefinitionId, LastAction · `Get-bCJobsJobInstancesByDynamicGroupId`
- `POST /v2.0/DynamicGroups/{dynamicGroupId}/AssignJobDefinition` · `Invoke-bCJobsAssignJobDefinitionToWindowsDynamicGroup`
- `GET /v2.0/UniversalDynamicGroups/{universalDynamicGroupId}/JobInstances` · filters JobDefinitionId, LastAction · `Get-bCJobsJobInstancesByUniversalDynamicGroupId`
- `POST /v2.0/UniversalDynamicGroups/{universalDynamicGroupId}/AssignJobDefinition` · `Invoke-bCJobsAssignJobDefinitionToUniversalDynamicGroup`
- `GET /v2.0/KioskReleases` · `Get-bCJobsKioskReleases`
- `POST /v2.0/KioskReleases` · `New-bCJobsKioskRelease`
- `GET /v2.0/KioskReleases/{id}` · `Get-bCJobsKioskRelease`
- `DELETE /v2.0/KioskReleases/{id}` · `Invoke-bCJobsWithdrawKioskRelease`
- `GET /v2.0/ADObjects/{adObjectId}/KioskReleases` · `Get-bCJobsKioskReleasesByAdObjectId`
- `GET /v2.0/JobDefinitions/{jobDefinitionId}/KioskReleases` · `Get-bCJobsKioskReleasesByJobDefinitionId`
- `GET /v2.0/Endpoints/{endpointId}/KioskReleases` · `Get-bCJobsKioskReleasesByEndpointId`
- `GET /v2.0/LogicalGroups/{logicalGroupId}/KioskReleases` · `Get-bCJobsKioskReleasesByLogicalGroupId`

## Compliance API (`compliance`)

- `GET /v2.0/DetectedRuleViolations` · `Get-bCComplianceDetectedRuleViolations`
- `GET /v2.0/Endpoints/{endpointId}/DetectedRuleViolations` · `Get-bCComplianceDetectedRuleViolationsForEndpoint`
- `GET /v2.0/DetectedVulnerabilities` · `Get-bCComplianceAllDetectedVulnerabilities`
- `GET /v2.0/WindowsEndpoints/{endpointId}/DetectedVulnerabilities` · `Get-bCComplianceDetectedVulnerabilitiesByEndpoint`
- `GET /v2.0/Rules` · `Get-bCComplianceAllMobileDeviceRules`
- `GET /v2.0/Rules/{id}` · `Get-bCComplianceMobileDeviceRule`
- `GET /v2.0/Vulnerabilities` · `Get-bCComplianceAllVulnerabilities`
- `GET /v2.0/Vulnerabilities/{id}` · `Get-bCComplianceVulnerability`

## Assets API (`assets`)

- `GET /v2.0/Assets` · filters DisplayName · `Get-bCAssetsAssets`
- `POST /v2.0/Assets` · `New-bCAssetsAsset`
- `GET /v2.0/Assets/{id}` · `Get-bCAssetsAsset`
- `PATCH /v2.0/Assets/{id}` (JSON Patch) · `Update-bCAssetsAsset`
- `DELETE /v2.0/Assets/{id}` · `Remove-bCAssetsAsset`
- `GET /v2.0/AssetStock/Assets` · filters DisplayName · `Get-bCAssetsAssetsAssetStock`
- `GET /v2.0/LogicalGroups/{logicalGroupId}/Assets` · filters DisplayName · `Get-bCAssetsAssetsByLogicalGroup`
- `GET /v2.0/OrgUnits/{orgUnitId}/Assets` · filters DisplayName · `Get-bCAssetsAssetsByOrgUnit`
- `GET /v2.0/WindowsEndpoint/{endpointId}/Assets` · filters DisplayName · `Get-bCAssetsAssetsByWindowsEndpoint`
- `GET /v2.0/ADObjects/{adObjectId}/Assets` · filters DisplayName · `Get-bCAssetsAssetsByADObject`
- `GET /v2.0/AssetStock/Folders` · filters Name · `Get-bCAssetsAssetStockFolders`
- `POST /v2.0/AssetStock/Folders` · `New-bCAssetsAssetStockFolder`
- `GET /v2.0/AssetStock/Folders/{id}` · `Get-bCAssetsAssetStockFolder`
- `PATCH /v2.0/AssetStock/Folders/{id}` (JSON Patch) · `Update-bCAssetsAssetStockFolder`
- `DELETE /v2.0/AssetStock/Folders/{id}` · `Remove-bCAssetsAssetStockFolder`
- `GET /v2.0/AssetStock/Folders/{folderId}/Folders` · filters Name, includeSubfolders · `Get-bCAssetsAssetStockFoldersByParentId`
- `GET /v2.0/AssetTypes/Folders` · filters Name · `Get-bCAssetsAssetTypeFolders`
- `POST /v2.0/AssetTypes/Folders` · `New-bCAssetsAssetTypeFolder`
- `GET /v2.0/AssetTypes/Folders/{id}` · `Get-bCAssetsAssetTypeFolder`
- `PATCH /v2.0/AssetTypes/Folders/{id}` (JSON Patch) · `Update-bCAssetsAssetTypeFolder`
- `DELETE /v2.0/AssetTypes/Folders/{id}` · `Remove-bCAssetsAssetTypeFolder`
- `GET /v2.0/AssetTypes/Folders/{folderId}/Folders` · filters Name, includeSubfolders · `Get-bCAssetsAssetTypeFoldersByParentId`
- `GET /v2.0/AssetTypes` · filters ShowSummary, Icon, AdditionalProperties · `Get-bCAssetsAssetTypes`
- `POST /v2.0/AssetTypes` · `New-bCAssetsAssetType`
- `GET /v2.0/AssetTypes/{id}` · `Get-bCAssetsAssetType`
- `DELETE /v2.0/AssetTypes/{id}` · `Remove-bCAssetsAssetType`

## Software API (`software`)

- `GET /v2.0/Bundles/{bundleId}/BundleApplications` · `Get-bCSoftwareBundleApplicationsByBundleId`
- `POST /v2.0/Bundles/{bundleId}/BundleApplications` · `Add-bCSoftwareApplicationToBundle`
- `GET /v2.0/BundleApplications` · `Get-bCSoftwareBundleApplications`
- `DELETE /v2.0/BundleApplications/{id}` · `Remove-bCSoftwareBundleApplicationById`
- `PATCH /v2.0/Bundles/{bundleId}/BundleApplications/{id}` (JSON Patch) · `Invoke-bCSoftwareReplaceApplicationInBundle`
- `GET /v2.0/Bundle/Folders` · filters Name · `Get-bCSoftwareBundleFolders`
- `POST /v2.0/Bundle/Folders` · `New-bCSoftwareBundleFolder`
- `GET /v2.0/Bundle/Folders/{id}` · `Get-bCSoftwareBundleFolder`
- `PATCH /v2.0/Bundle/Folders/{id}` (JSON Patch) · `Update-bCSoftwareBundleFolder`
- `DELETE /v2.0/Bundle/Folders/{id}` · `Remove-bCSoftwareBundleFolder`
- `GET /v2.0/Bundle/Folders/{folderId}/Folders` · filters Name, includeSubfolders · `Get-bCSoftwareBundleFoldersByFolderId`
- `GET /v2.0/Bundles/{id}` · `Get-bCSoftwareBundle`
- `DELETE /v2.0/Bundles/{id}` · `Remove-bCSoftwareBundle`
- `GET /v2.0/Bundles` · filters Name · `Get-bCSoftwareSoftwareBundles`
- `POST /v2.0/Bundles` · `New-bCSoftwareBundle`
- `GET /v2.0/InstalledWindowsSoftware` · filters Category · `Get-bCSoftwareInstalledWindowsSoftware`
- `GET /v2.0/WindowsEndpoints/{endpointId}/InstalledWindowsSoftware` · filters Category · `Get-bCSoftwareInstalledWindowsSoftwareByEndpointId`
- `GET /v2.0/LogicalGroups/{logicalGroupId}/InstalledWindowsSoftware` · filters includeSubfolders, Category · `Get-bCSoftwareInstalledWindowsSoftwareByLogicalGroupId`
- `GET /v2.0/UniversalDynamicGroups/{universalDynamicGroupId}/InstalledWindowsSoftware` · filters Category · `Get-bCSoftwareInstalledWindowsSoftwareByUniversalDynamicGroupId`

## Defense Control API (`defensecontrol`)

- `GET /v2.0/BitLocker/WindowsEndpoints` · `Get-bCDefensecontrolBitLockerStates`
- `GET /v2.0/BitLocker/WindowsEndpoints/{id}` · `Get-bCDefensecontrolBitLockerStatesByWindowsEndpointId`
- `GET /v2.0/BitLocker/WindowsEndpoints/{id}/Secrets` · `Get-bCDefensecontrolBitLockerSecretsByWindowsEndpointId`
- `PATCH /v2.0/BitLocker/WindowsEndpoints/{id}/Secrets` (JSON Patch) · `Update-bCDefensecontrolBitLockerPinByWindowsEndpointId`
- `GET /v2.0/LocalAdministrativeAccounts/WindowsEndpoints/{id}` · `Get-bCDefensecontrolLocalAdminUserCredentialsByWindowsEndpointId`
- `PATCH /v2.0/LocalAdministrativeAccounts/WindowsEndpoints/{id}` (JSON Patch) · `Update-bCDefensecontrolLocalAdminUserCredentialsForWindowsEndpointId`
- `POST /v2.0/LocalAdministrativeAccounts/WindowsEndpoints/{id}/TriggerUpdateOnClient` · filters timeout · `Invoke-bCDefensecontrolTriggerUpdateOnClient`
- `GET /v2.0/MicrosoftDefender/Threats` · `Get-bCDefensecontrolMicrosoftDefenderThreats`
- `GET /v2.0/MicrosoftDefender/Threats/{id}` · `Get-bCDefensecontrolMicrosoftDefenderThreat`
- `GET /v2.0/MicrosoftDefender/WindowsEndpoints/{endpointId}/Threats` · `Get-bCDefensecontrolMicrosoftDefenderThreatsByWindowsEndpointId`
- `GET /v2.0/MicrosoftDefender/LogicalGroups/{logicalGroupId}/Threats` · filters includeSubfolders · `Get-bCDefensecontrolMicrosoftDefenderThreatsByLogicalGroupId`
- `GET /v2.0/MicrosoftDefender/WindowsEndpoints` · `Get-bCDefensecontrolMicrosoftDefenderStates`
- `GET /v2.0/MicrosoftDefender/WindowsEndpoints/{id}` · `Get-bCDefensecontrolMicrosoftDefenderStatesByWindowsEndpointId`

## Variables API (`variables`)

- `GET /v2.0/VariableDefinitions` · filters Name, Category, Scope · `Get-bCVariablesVariableDefinitions`
- `POST /v2.0/VariableDefinitions` · `New-bCVariablesVariableDefinition`
- `GET /v2.0/VariableDefinitions/{id}` · `Get-bCVariablesVariableDefinitionById`
- `PATCH /v2.0/VariableDefinitions/{id}` (JSON Patch) · `Update-bCVariablesVariableDefinition`
- `DELETE /v2.0/VariableDefinitions/{id}` · `Remove-bCVariablesVariableDefinition`
- `GET /v2.0/VariableInstances` · filters Name, Category, Scope · `Get-bCVariablesVariableInstances`
- `GET /v2.0/VariableInstances/{id}` · `Get-bCVariablesVariableInstanceById`
- `PATCH /v2.0/VariableInstances/{id}` (JSON Patch) · `Update-bCVariablesVariableInstance`
- `GET /v2.0/Endpoints/{endpointId}/VariableInstances` · filters Name, Category, Scope · `Get-bCVariablesVariableInstancesByEndpointId`
- `GET /v2.0/LogicalGroups/{logicalGroupId}/VariableInstances` · filters Name, Category, Scope · `Get-bCVariablesVariableInstancesByLogicalGroupId`
- `GET /v2.0/ADObjects/{adObjectId}/VariableInstances` · filters Name, Category, Scope · `Get-bCVariablesVariableInstancesByADObjectId`
- `GET /v2.0/WindowsJobDefinitions/{windowsJobDefinitionId}/VariableInstances` · filters Name, Category, Scope · `Get-bCVariablesVariableInstancesByWindowsJobDefinitonId`
- `GET /v2.0/WindowsApplications/{windowsApplicationId}/VariableInstances` · filters Name, Category, Scope · `Get-bCVariablesVariableInstancesByWindowsApplicationId`

## Endpoints API (`endpoints`)

- `GET /v2.0/AndroidEndpoints` · filters DisplayName · `Get-bCEndpointsAndroidEndpoints`
- `POST /v2.0/AndroidEndpoints` · `New-bCEndpointsAndroidEndpoint`
- `GET /v2.0/AndroidEndpoints/{id}` · `Get-bCEndpointsAndroidEndpoint`
- `PATCH /v2.0/AndroidEndpoints/{id}` (JSON Patch) · `Update-bCEndpointsAndroidEndpoint`
- `DELETE /v2.0/AndroidEndpoints/{id}` · `Remove-bCEndpointsAndroidEndpoint`
- `GET /v2.0/LogicalGroups/{logicalGroupId}/AndroidEndpoints` · filters DisplayName, includeSubfolders · `Get-bCEndpointsAndroidEndpointsByLogicalGroupId`
- `GET /v2.0/StaticGroups/{staticGroupId}/AndroidEndpoints` · filters DisplayName · `Get-bCEndpointsAndroidEndpointsByStaticGroupId`
- `GET /v2.0/ADUsers/{adUserId}/AndroidEndpoints` · filters DisplayName · `Get-bCEndpointsAndroidEndpointsByADObjectId`
- `GET /v2.0/UniversalDynamicGroups/{universalDynamicGroupId}/AndroidEndpoints` · filters DisplayName · `Get-bCEndpointsAndroidEndpointsByUniversalDynamicGroupId`
- `POST /v2.0/AndroidEndpoints/{id}/StartEnrollment` · `Start-bCEndpointsAndroidEndpointEnrollment`
- `GET /v2.0/Endpoints` · filters DisplayName, HostName · `Get-bCEndpointsEndpoints`
- `GET /v2.0/Endpoints/{id}` · `Get-bCEndpointsEndpoint`
- `DELETE /v2.0/Endpoints/{id}` · `Remove-bCEndpointsEndpoint`
- `GET /v2.0/ADUsers/{adUserId}/Endpoints` · filters DisplayName, HostName · `Get-bCEndpointsEndpointsByADObjectId`
- `GET /v2.0/LogicalGroups/{logicalGroupId}/Endpoints` · filters DisplayName, HostName, includeSubfolders · `Get-bCEndpointsEndpointsByLogicalGroupId`
- `GET /v2.0/StaticGroups/{staticGroupId}/Endpoints` · filters DisplayName, HostName · `Get-bCEndpointsEndpointsByStaticGroupId`
- `GET /v2.0/DynamicGroups/{dynamicGroupId}/Endpoints` · filters DisplayName, HostName · `Get-bCEndpointsEndpointsByDynamicGroupId`
- `GET /v2.0/UniversalDynamicGroups/{universalDynamicGroupId}/Endpoints` · filters DisplayName, HostName · `Get-bCEndpointsEndpointsByUniversalDynamicGroupId`
- `GET /v2.0/Endpoints/{id}/MaintenanceWindow` · `Get-bCEndpointsMaintenanceWindowForEndpointById`
- `POST /v2.0/Endpoints/{id}/MaintenanceWindow` · `New-bCEndpointsMaintenanceWindowForEndpointById`
- `PATCH /v2.0/Endpoints/{id}/MaintenanceWindow` (JSON Patch) · `Update-bCEndpointsMaintenanceWindowForEndpointById`
- `DELETE /v2.0/Endpoints/{id}/MaintenanceWindow` · `Remove-bCEndpointsMaintenanceWindowForEndpointById`
- `POST /v2.0/Endpoints/{endpointId}/EntraIdData` · `Set-bCEndpointsEntraIdEndpointData`
- `DELETE /v2.0/Endpoints/{endpointId}/EntraIdData` · `Remove-bCEndpointsEntraIdEndpointData`
- `GET /v2.0/EntraIdData/{deviceId}` · `Get-bCEndpointsEntraIdEndpointDataByDeviceId`
- `GET /v2.0/IosEndpoints` · filters DisplayName · `Get-bCEndpointsIOSEndpoints`
- `POST /v2.0/IosEndpoints` · `New-bCEndpointsIOSEndpoint`
- `GET /v2.0/IosEndpoints/{id}` · `Get-bCEndpointsIOSEndpoint`
- `PATCH /v2.0/IosEndpoints/{id}` (JSON Patch) · `Update-bCEndpointsIOSEndpoint`
- `DELETE /v2.0/IosEndpoints/{id}` · `Remove-bCEndpointsIOSEndpoint`
- `GET /v2.0/LogicalGroups/{logicalGroupId}/IosEndpoints` · filters DisplayName, includeSubfolders · `Get-bCEndpointsIOSEndpointsByLogicalGroupId`
- `GET /v2.0/StaticGroups/{staticGroupId}/IosEndpoints` · filters DisplayName · `Get-bCEndpointsIOSEndpointsByStaticGroupId`
- `GET /v2.0/ADUsers/{adUserId}/IosEndpoints` · filters DisplayName · `Get-bCEndpointsIOSEndpointsByADObjectId`
- `GET /v2.0/UniversalDynamicGroups/{universalDynamicGroupId}/IosEndpoints` · filters DisplayName · `Get-bCEndpointsIOSEndpointsByUniversalDynamicGroupId`
- `POST /v2.0/IosEndpoints/{id}/StartEnrollment` · `Start-bCEndpointsIosEndpointEnrollment`
- `GET /v2.0/LinuxEndpoints` · filters DisplayName, HostName · `Get-bCEndpointsLinuxEndpoints`
- `POST /v2.0/LinuxEndpoints` · `New-bCEndpointsLinuxEndpoint`
- `GET /v2.0/LinuxEndpoints/{id}` · `Get-bCEndpointsLinuxEndpoint`
- `DELETE /v2.0/LinuxEndpoints/{id}` · `Remove-bCEndpointsLinuxEndpoint`
- `PATCH /v2.0/LinuxEndpoints/{id}` (JSON Patch) · `Update-bCEndpointsLinuxEndpoint`
- `GET /v2.0/ADUsers/{adUserId}/LinuxEndpoints` · filters DisplayName, HostName · `Get-bCEndpointsLinuxEndpointsByADObjectId`
- `GET /v2.0/LogicalGroups/{logicalGroupId}/LinuxEndpoints` · filters DisplayName, HostName, includeSubfolders · `Get-bCEndpointsLinuxEndpointsByLogicalGroupId`
- `GET /v2.0/StaticGroups/{staticGroupId}/LinuxEndpoints` · filters DisplayName, HostName · `Get-bCEndpointsLinuxEndpointsByStaticGroupId`
- `GET /v2.0/UniversalDynamicGroups/{universalDynamicGroupId}/LinuxEndpoints` · filters DisplayName, HostName · `Get-bCEndpointsLinuxEndpointsByUniversalDynamicGroupId`
- `GET /v2.0/LogicalGroups` · filters Name, Dip, Domain · `Get-bCEndpointsLogicalGroups`
- `POST /v2.0/LogicalGroups` · `New-bCEndpointsLogicalGroup`
- `GET /v2.0/LogicalGroups/{id}` · `Get-bCEndpointsLogicalGroup`
- `PATCH /v2.0/LogicalGroups/{id}` (JSON Patch) · `Update-bCEndpointsLogicalGroup`
- `DELETE /v2.0/LogicalGroups/{id}` · `Remove-bCEndpointsLogicalGroup`
- `GET /v2.0/LogicalGroups/{logicalGroupId}/LogicalGroups` · filters Name, Dip, Domain, includeSubfolders · `Get-bCEndpointsLogicalGroupsByLogicalGroupId`
- `GET /v2.0/LogicalGroups/{id}/MaintenanceWindow` · `Get-bCEndpointsMaintenanceWindowForLogicalGroupById`
- `POST /v2.0/LogicalGroups/{id}/MaintenanceWindow` · `New-bCEndpointsMaintenanceWindowForLogicalGroupById`
- `PATCH /v2.0/LogicalGroups/{id}/MaintenanceWindow` (JSON Patch) · `Update-bCEndpointsMaintenanceWindowForLogicalGroupById`
- `DELETE /v2.0/LogicalGroups/{id}/MaintenanceWindow` · `Remove-bCEndpointsMaintenanceWindowForLogicalGroupById`
- `GET /v2.0/MacEndpoints` · filters DisplayName, HostName · `Get-bCEndpointsMacEndpoints`
- `POST /v2.0/MacEndpoints` · `New-bCEndpointsMacEndpoint`
- `GET /v2.0/MacEndpoints/{id}` · `Get-bCEndpointsMacEndpoint`
- `PATCH /v2.0/MacEndpoints/{id}` (JSON Patch) · `Update-bCEndpointsMacEndpoint`
- `DELETE /v2.0/MacEndpoints/{id}` · `Remove-bCEndpointsMacEndpoint`
- `GET /v2.0/LogicalGroups/{logicalGroupId}/MacEndpoints` · filters DisplayName, HostName, includeSubfolders · `Get-bCEndpointsMacEndpointsByLogicalGroupId`
- `GET /v2.0/StaticGroups/{staticGroupId}/MacEndpoints` · filters DisplayName, HostName · `Get-bCEndpointsMacEndpointsByStaticGroupId`
- `GET /v2.0/ADUsers/{adUserId}/MacEndpoints` · filters DisplayName, HostName · `Get-bCEndpointsMacEndpointsByADObjectId`
- `GET /v2.0/UniversalDynamicGroups/{universalDynamicGroupId}/MacEndpoints` · filters DisplayName, HostName · `Get-bCEndpointsMacEndpointsByUniversalDynamicGroupId`
- `POST /v2.0/MacEndpoints/{id}/StartEnrollment` · `Start-bCEndpointsMacEndpointEnrollment`
- `GET /v2.0/NetworkEndpoints` · filters DisplayName, HostName · `Get-bCEndpointsNetworkEndpoints`
- `POST /v2.0/NetworkEndpoints` · `New-bCEndpointsNetworkEndpoint`
- `GET /v2.0/NetworkEndpoints/{id}` · `Get-bCEndpointsNetworkEndpoint`
- `DELETE /v2.0/NetworkEndpoints/{id}` · `Remove-bCEndpointsNetworkEndpoint`
- `PATCH /v2.0/NetworkEndpoints/{id}` (JSON Patch) · `Update-bCEndpointsNetworkEndpoint`
- `GET /v2.0/LogicalGroups/{logicalGroupId}/NetworkEndpoints` · filters DisplayName, HostName, includeSubfolders · `Get-bCEndpointsNetworkEndpointsByLogicalGroupId`
- `GET /v2.0/StaticGroups/{staticGroupId}/NetworkEndpoints` · filters DisplayName, HostName · `Get-bCEndpointsNetworkEndpointsByStaticGroupId`
- `GET /v2.0/UniversalDynamicGroups/{universalDynamicGroupId}/NetworkEndpoints` · filters DisplayName, HostName · `Get-bCEndpointsNetworkEndpointsByUniversalDynamicGroupId`
- `GET /v2.0/UnmanagedEndpoints` · `Get-bCEndpointsAllUnmanagedEndpoints`
- `GET /v2.0/UnmanagedEndpoints/{id}` · `Get-bCEndpointsUnmanagedEndpoint`
- `DELETE /v2.0/UnmanagedEndpoints/{id}` · `Remove-bCEndpointsUnmanagedEndpoint`
- `GET /v2.0/WindowsEndpoints` · filters Domain, EntraIdDeviceId, DisplayName, HostName · `Get-bCEndpointsWindowsEndpoints`
- `POST /v2.0/WindowsEndpoints` · `New-bCEndpointsWindowsEndpoint`
- `GET /v2.0/WindowsEndpoints/{id}` · `Get-bCEndpointsWindowsEndpoint`
- `PATCH /v2.0/WindowsEndpoints/{id}` (JSON Patch) · `Update-bCEndpointsWindowsEndpoint`
- `DELETE /v2.0/WindowsEndpoints/{id}` · `Remove-bCEndpointsWindowsEndpoint`
- `POST /v2.0/WindowsEndpoints/{id}/StartEnrollment` · `Start-bCEndpointsWindowsEndpointEnrollment`
- `POST /v2.0/WindowsEndpoints/{id}/TriggerInstallationViaIntune` · `Invoke-bCEndpointsTriggerInstallationViaIntune`
- `GET /v2.0/ADUsers/{adUserId}/WindowsEndpoints` · filters Domain, EntraIdDeviceId, DisplayName, HostName · `Get-bCEndpointsWindowsEndpointsByADObjectId`
- `GET /v2.0/LogicalGroups/{logicalGroupId}/WindowsEndpoints` · filters Domain, EntraIdDeviceId, DisplayName, HostName, includeSubfolders · `Get-bCEndpointsWindowsEndpointsByLogicalGroupId`
- `GET /v2.0/StaticGroups/{staticGroupId}/WindowsEndpoints` · filters Domain, EntraIdDeviceId, DisplayName, HostName · `Get-bCEndpointsWindowsEndpointsByStaticGroupId`
- `GET /v2.0/DynamicGroups/{dynamicGroupId}/WindowsEndpoints` · filters Domain, EntraIdDeviceId, DisplayName, HostName · `Get-bCEndpointsWindowsEndpointsByDynamicGroupId`
- `GET /v2.0/UniversalDynamicGroups/{universalDynamicGroupId}/WindowsEndpoints` · filters Domain, EntraIdDeviceId, DisplayName, HostName · `Get-bCEndpointsWindowsEndpointsByUniversalDynamicGroupId`

## Operating Systems API (`operatingsystems`)

- `GET /v2.0/Folders` · filters Name · `Get-bCOperatingsystemsFolders`
- `POST /v2.0/Folders` · `New-bCOperatingsystemsFolder`
- `GET /v2.0/Folders/{id}` · `Get-bCOperatingsystemsFolder`
- `PATCH /v2.0/Folders/{id}` (JSON Patch) · `Update-bCOperatingsystemsFolder`
- `DELETE /v2.0/Folders/{id}` · `Remove-bCOperatingsystemsFolder`
- `GET /v2.0/Folders/{folderId}/Folders` · filters Name, includeSubfolders · `Get-bCOperatingsystemsFoldersByFolderId`
- `GET /v2.0/WindowsEndpoints` · `Get-bCOperatingsystemsWindowsEndpoints`
- `GET /v2.0/WindowsEndpoints/{id}` · `Get-bCOperatingsystemsWindowsEndpoint`
- `PATCH /v2.0/WindowsEndpoints/{id}` (JSON Patch) · `Update-bCOperatingsystemsWindowsEndpoint`

## Universal Dynamic Groups API (`universaldynamicgroups`)

- `GET /v2.0/UniversalDynamicGroups` · filters Name · `Get-bCUniversaldynamicgroupsUniversalDynamicGroups`
- `GET /v2.0/UniversalDynamicGroups/{id}` · `Get-bCUniversaldynamicgroupsUniversalDynamicGroup`
- `GET /v2.0/Folders/{folderId}/UniversalDynamicGroups` · filters Name, includeSubfolders · `Get-bCUniversaldynamicgroupsUniversalDynamicGroupsByFolderId`
- `GET /v2.0/UniversalDynamicGroupsFolder` · filters Name · `Get-bCUniversaldynamicgroupsFolders`
- `GET /v2.0/UniversalDynamicGroupsFolder/{id}` · `Get-bCUniversaldynamicgroupsFolder`
- `GET /v2.0/UniversalDynamicGroupsFolder/{folderId}/Folders` · filters Name, includeSubFolders · `Get-bCUniversaldynamicgroupsFoldersByFolderId`

## Active Directory API (`activedirectory`)

- `GET /v2.0/ADGroups` · `Get-bCActivedirectoryADGroups`
- `GET /v2.0/ADGroups/{id}` · `Get-bCActivedirectoryADGroupById`
- `GET /v2.0/ADGroups/{adGroupId}/ADGroups` · filters includeIndirect · `Get-bCActivedirectoryADGroupsByADGroupId`
- `GET /v2.0/OrgUnits/{orgUnitId}/ADGroups` · filters includeSubOrgUnit · `Get-bCActivedirectoryADGroupsByOrgUnitId`
- `GET /v2.0/ADObjects` · `Get-bCActivedirectoryADObjects`
- `GET /v2.0/ADObjects/{id}` · `Get-bCActivedirectoryADObjectById`
- `GET /v2.0/ADObjects/{id}/ADGroupMemberships` · filters includeIndirect · `Get-bCActivedirectoryADObjectMemberships`
- `GET /v2.0/ADGroups/{adGroupId}/ADObjects` · filters includeIndirect · `Get-bCActivedirectoryADObjectsByADGroupId`
- `GET /v2.0/OrgUnits/{orgUnitId}/ADObjects` · filters includeSubOrgUnit · `Get-bCActivedirectoryADObjectsByOrgUnitId`
- `GET /v2.0/ADUsers` · `Get-bCActivedirectoryADUsers`
- `GET /v2.0/ADUsers/{id}` · `Get-bCActivedirectoryADUserById`
- `GET /v2.0/ADGroups/{adGroupId}/ADUsers` · filters includeIndirect · `Get-bCActivedirectoryADUsersByADGroupId`
- `GET /v2.0/OrgUnits/{orgUnitId}/ADUsers` · filters includeSubOrgUnit · `Get-bCActivedirectoryADUsersByOrgUnitId`
- `GET /v2.0/OrgUnits` · filters Name · `Get-bCActivedirectoryOrgUnits`
- `GET /v2.0/OrgUnits/{id}` · `Get-bCActivedirectoryOrgUnit`
- `GET /v2.0/OrgUnits/{orgUnitId}/OrgUnits` · filters Name, includeSubOrgUnits · `Get-bCActivedirectoryOrgUnitsByOrgUnitId`

## Update Management API (`updatemanagement`)

- `GET /v2.0/WindowsEndpoints` · `Get-bCUpdatemanagementWindowsEndpoints`
- `GET /v2.0/WindowsEndpoints/{id}` · `Get-bCUpdatemanagementWindowsEndpoint`
- `PATCH /v2.0/WindowsEndpoints/{id}` (JSON Patch) · `Update-bCUpdatemanagementWindowsEndpoint`
