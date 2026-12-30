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
    [Parameter(Mandatory = $true, Position = 0, ValueFromRemainingArguments = $true)]
    [string[]]$Command
)

$exitCode = 1
try {
    $outputFile = [System.IO.Path]::GetTempFileName()

    if ($Command[0] -match '^wintweaks(?:\.exe)?$') {
        $commandArgs = @($Command | Select-Object -Skip 1)
    } else {
        $commandArgs = @($Command)
    }
    $quotedArgs = @("wintweaks") + $commandArgs | ForEach-Object {
        "'" + $_.Replace("'", "''") + "'"
    }
    $quotedOutput = "'" + $outputFile.Replace("'", "''") + "'"
    $elevatedCommand = "`$ErrorActionPreference = 'Stop'; try { & " +
        ($quotedArgs -join " ") +
        " 2>&1 | Set-Content -LiteralPath $quotedOutput -Encoding utf8; exit `$LASTEXITCODE } " +
        "catch { `$_ | Set-Content -LiteralPath $quotedOutput -Encoding utf8; exit 1 }"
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
        -PassThru

    $exitCode = $process.ExitCode
    $output = Get-Content $outputFile -Encoding UTF8 -ErrorAction Stop

    if ($output) {
        $output | Write-Host
    }
    if ($Command -notcontains "--json") {
        if ($exitCode -eq 0) {
            Write-Host "`n[OK] Command completed successfully (exit code: $exitCode)" -ForegroundColor Green
        } else {
            Write-Host "`n[ERROR] Command failed with exit code: $exitCode" -ForegroundColor Red
        }
    }
} catch {
    $exitCode = 1
    Write-Host "Failed to start elevated process: $_" -ForegroundColor Red
} finally {
    if (Test-Path Variable:outputFile) {
        Remove-Item $outputFile -ErrorAction SilentlyContinue
    }
}
exit $exitCode
