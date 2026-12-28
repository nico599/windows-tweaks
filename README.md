# Windows Tweaks - Privacy & Security Hardening Tool

A Python tool for programmatically querying, applying, and saving Windows 11 group policy and registry configurations focused on **privacy** and **security**.

## Features

- **Query current settings** — Inspect current registry values and GPO settings
- **Apply hardening tweaks** — Programmatically set security-focused registry keys and policies
- **Save/load profiles** — Export and import your configuration as JSON
- **Focus areas**: privacy, security, attack surface reduction

## Installation

```bash
pip install -e .
```

## Usage

### Query current settings

Check the current state of all defined tweaks:

```bash
wintweaks query
```

Save results to a JSON file:

```bash
wintweaks query -o profile.json
```

### Apply tweaks

Apply all defined privacy and security tweaks:

```bash
wintweaks apply
```

Preview changes without applying (dry-run):

```bash
wintweaks apply --dry-run
```

### Save/Load profiles

Save the current state of all tweaks:

```bash
wintweaks save current.json
```

Load a previously saved profile to inspect results:

```bash
wintweaks load current.json
```

### Custom config

Use a custom tweaks configuration:

```bash
wintweaks query -c /path/to/custom-tweaks.yaml
wintweaks apply -c /path/to/custom-tweaks.yaml
```

### AppX Bloatware Management

List all installed AppX packages:

```bash
wintweaks appx_list_all
```

List removable bloatware packages (gaming packages like Xbox Game Bar are preserved):

```bash
wintweaks appx_list_bloatware
```

Remove all identified bloatware:

```bash
wintweaks appx_remove_all
```

Remove a specific package by name:

```bash
wintweaks appx_remove Microsoft.BingNews
```

## Configuration

Edit `config/tweaks.yaml` to customize the registry keys, GPO settings, and default values.

## Project Structure

```
windows-tweaks/
├── config/          # tweak definitions (tweaks.yaml)
├── src/windows_tweaks/
│   ├── core/        # Registry & GPO operations
│   ├── registry/    # Registry-specific tweaks
│   ├── policy/      # Group Policy tweaks
│   └── cli/         # Command-line interface
├── tests/           # Unit tests
└── docs/            # Documentation
```
