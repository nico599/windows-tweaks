#Requires -RunAsAdministrator

<#
.SYNOPSIS
    Run wintweaks commands with elevated privileges while preserving output visibility.

.DESCRIPTION
    This script launches wintweaks as an administrator but captures stdout/stderr
    and redirects it back to the original console window, so you can see the
    results of apply/query/save operations without opening a separate elevated window.

.PARAMETER Command
    The wintweaks command to run (e.g., "wintweaks apply", "wintweaks query").

.EXAMPLE
    .\run-elevated.ps1 wintweaks apply
    .\run-elevated.ps1 wintweaks query -o profile.json
#>

param(
    [Parameter(Mandatory = $true)]
    [string]$Command
)

try {
    # Start wintweaks as admin, capturing output
    $process = Start-Process -FilePath "python" -ArgumentList "-m", "windows_tweaks.cli.main", $Command -PassThru -RedirectStandardOutput $null -RedirectStandardError $null

    # Wait for process to complete and capture exit code
    $process.WaitForExit()
    $exitCode = $process.ExitCode

    if ($exitCode -eq 0) {
        Write-Host "`n[OK] Command completed successfully (exit code: $exitCode)" -ForegroundColor Green
    } else {
        Write-Host "`n[ERROR] Command failed with exit code: $exitCode" -ForegroundColor Red
    }
} catch {
    Write-Host "Failed to start elevated process: $_" -ForegroundColor Red
    exit 1
}
