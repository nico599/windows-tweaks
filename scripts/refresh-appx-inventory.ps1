# Run from an elevated or normal PowerShell.
# Produces config/appx-inventory.json for conversion to the repository catalog.

param(
    [string]$OutputPath = (Join-Path $PSScriptRoot '..\config\appx-inventory.json')
)

$packages = Get-AppxPackage -AllUsers | Sort-Object Name
$records = foreach ($package in $packages) {
    $manifest = $null
    $manifestDisplayName = $null
    $manifestDescription = $null
    $manifestLogo = $null
    $applications = @()
    $dependencies = @()

    try {
        $manifest = Get-AppxPackageManifest -Package $package
        $manifestDisplayName = $manifest.Package.Properties.DisplayName
        $manifestDescription = $manifest.Package.Properties.Description
        $manifestLogo = $manifest.Package.Properties.Logo
        $applications = @(
            $manifest.Package.Applications.Application | ForEach-Object {
                [ordered]@{
                    Id = $_.Id
                    Executable = $_.Executable
                    EntryPoint = $_.EntryPoint
                    StartPage = $_.StartPage
                }
            }
        )
        $dependencies = @(
            $manifest.Package.Dependencies.PackageDependency | ForEach-Object {
                [ordered]@{
                    Name = $_.Name
                    Publisher = $_.Publisher
                    MinVersion = $_.MinVersion
                }
            }
        )
    } catch {
        # Package manifests can be missing or temporarily unavailable.
    }

    [ordered]@{
        Name = [string]$package.Name
        PackageFullName = [string]$package.PackageFullName
        Publisher = [string]$package.Publisher
        PublisherId = [string]$package.PublisherId
        Version = [string]$package.Version
        Architecture = [string]$package.Architecture
        InstallLocation = [string]$package.InstallLocation
        Status = [string]$package.Status
        IsFramework = [bool]$package.IsFramework
        IsResourcePackage = [bool]$package.IsResourcePackage
        IsBundle = [bool]$package.IsBundle
        IsDevelopmentMode = [bool]$package.IsDevelopmentMode
        IsPartiallyStaged = [bool]$package.IsPartiallyStaged
        ManifestDisplayName = [string]$manifestDisplayName
        ManifestDescription = [string]$manifestDescription
        ManifestLogo = [string]$manifestLogo
        Applications = $applications
        Dependencies = $dependencies
    }
}

$output = [ordered]@{
    GeneratedAt = (Get-Date).ToString('o')
    Packages = @($records)
}
$outputPath = [System.IO.Path]::GetFullPath($OutputPath)
$outputDirectory = Split-Path -Parent $outputPath
if (-not (Test-Path $outputDirectory)) {
    New-Item -ItemType Directory -Path $outputDirectory -Force | Out-Null
}
$output | ConvertTo-Json -Depth 8 | Set-Content -Path $outputPath -Encoding utf8
Write-Host "Wrote $($records.Count) AppX package records to $outputPath"
