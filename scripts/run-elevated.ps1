<#
.SYNOPSIS
    Run wintweaks commands with elevated privileges while preserving output visibility.

.DESCRIPTION
    This script starts an elevated PowerShell process, captures stdout/stderr,
    waits for completion, and prints the captured output in the original
    console window. This avoids a disappearing elevated window.

.PARAMETER Command
    The wintweaks command to run (e.g., apply, query, or "wintweaks apply").

.EXAMPLE
    .\scripts\run-elevated.ps1 apply
    .\scripts\run-elevated.ps1 query -o profile.json
#>

param(
    [Parameter(Mandatory = $true)]
    [string[]]$Command
)

try {
    $outputFile = [System.IO.Path]::GetTempFileName()
    $errorFile = [System.IO.Path]::GetTempFileName()

    $commandText = $Command -join " "
    if ($commandText -notmatch '^\s*wintweaks(?:\.exe)?\s') {
        $commandText = "wintweaks $commandText"
    }
    $elevatedCommand = "& $commandText"
    $encodedCommand = [Convert]::ToBase64String(
        [Text.Encoding]::Unicode.GetBytes($elevatedCommand)
    )
    $arguments = @(
        "-NoProfile",
        "-EncodedCommand",
        $encodedCommand
    )

    $process = Start-Process `
        -FilePath "powershell.exe" `
        -ArgumentList $arguments `
        -Verb RunAs `
        -Wait `
        -PassThru `
        -RedirectStandardOutput $outputFile `
        -RedirectStandardError $errorFile

    $exitCode = $process.ExitCode
    $output = Get-Content $outputFile -ErrorAction SilentlyContinue
    $errorOutput = Get-Content $errorFile -ErrorAction SilentlyContinue

    if ($output) {
        $output | Write-Host
    }
    if ($errorOutput) {
        $errorOutput | Write-Host -ForegroundColor Red
    }

    if ($exitCode -eq 0) {
        Write-Host "`n[OK] Command completed successfully (exit code: $exitCode)" -ForegroundColor Green
    } else {
        Write-Host "`n[ERROR] Command failed with exit code: $exitCode" -ForegroundColor Red
    }
} catch {
    Write-Host "Failed to start elevated process: $_" -ForegroundColor Red
    exit 1
} finally {
    if (Test-Path Variable:outputFile) {
        Remove-Item $outputFile -ErrorAction SilentlyContinue
    }
    if (Test-Path Variable:errorFile) {
        Remove-Item $errorFile -ErrorAction SilentlyContinue
    }
}
