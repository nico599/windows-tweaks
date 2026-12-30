# Run from an elevated PowerShell.

$ErrorActionPreference = 'Continue'

Write-Host '=== GPO diagnostic ==='
Write-Host ('Admin: ' + ([Security.Principal.WindowsPrincipal] `
    [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
        [Security.Principal.WindowsBuiltInRole]::Administrator
    ))

Write-Host 'PowerShell:'
$PSVersionTable.PSVersion

Write-Host 'GroupPolicy module:'
Get-Module -ListAvailable GroupPolicy | Format-Table Name,Version,Path

Write-Host 'Local GPO:'
Get-GPO -Name 'Win11Hardening-Local' -ErrorAction SilentlyContinue |
    Format-Table DisplayName,Id,DomainName

Write-Host 'Test registry setting:'
$testKey = 'HKLM\SOFTWARE\Policies\Microsoft\WindowsTweaksDiagnostic'
Set-GPRegistryValue `
    -Name 'Win11Hardening-Local' `
    -Key $testKey `
    -ValueName 'DiagnosticDWORD' `
    -Type DWord `
    -Value 1

Get-GPRegistryValue `
    -Name 'Win11Hardening-Local' `
    -Key $testKey `
    -ValueName 'DiagnosticDWORD' |
    Format-Table Key,ValueName,Type,Value
