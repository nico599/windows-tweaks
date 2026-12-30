# Windows Tweaks

A Python CLI tool for programmatically querying, applying, and saving Windows 11 group policy and registry configurations focused on **privacy**, **security**, and **performance**. Includes an interactive profile generator and AppX bloatware management.

![Python](https://img.shields.io/badge/python-3.9+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## Features

- **Query current settings** — Inspect current registry values and GPO settings across privacy, security, and performance categories
- **Apply hardening tweaks** — Programmatically set security-focused registry keys and policies with dry-run support
- **Save/load profiles** — Export and import your configuration as JSON for backup or sharing
- **Smart profile generator** — Interactive wizard that asks about your usage (Copilot, Teams, OneDrive, Office 365, Xbox) and generates a tailored configuration
- **AppX bloatware management** — List and remove unnecessary Windows packages while preserving gaming features (Xbox Game Bar, Game Mode)
- **Group Policy integration** — Full GPO query and apply operations via PowerShell

## Installation

```bash
pip install -e .
```

> **Note:** This tool is designed for **Windows 10/11**. Registry and Group Policy operations require Windows-specific APIs. Development can occur on any platform, but execution requires Windows.

### Dependencies & Requirements

- **Python 3.9+** — Required for the core functionality. Download from [python.org](https://www.python.org/downloads/) if not already installed. Make sure "Add Python to PATH" is checked during installation.
- **pip (Python package manager)** — Comes bundled with Python 3.4+. Verify with `python --version` and `pip --version`. If missing, install via `get-pip.py` or your system package manager.
- **pywin32 (>=305)** — Provides access to Windows Registry API via `ctypes.windll`. Install with: `pip install pywin32`
- **PyYAML (>=6.0)** — Used for parsing tweak configuration files. Install with: `pip install pyyaml`
- **click (>=8.0)** — CLI framework. Install with: `pip install click`
- **Administrator privileges** — Required for applying registry changes, modifying Group Policy, and running GPO operations. On Windows, run the command prompt or PowerShell as Administrator before executing `wintweaks apply`, `wintweaks gpo_apply`, etc.

### Auto-Update

Keep your tool up to date using Git-based auto-update:

```bash
# Update from main branch (stable)
wintweaks update --branch main

# Update from dev branch (latest features)
wintweaks update --branch dev
```

The update mechanism uses `git clone` to fetch the latest code and replaces the installed package. Always back up your current configuration before updating.

## Usage

The default command list focuses on the main privacy, security, and
performance workflows. Advanced GPO, AppX, and state-maintenance commands
remain available for compatibility, but are hidden from normal help output.
Run `wintweaks COMMAND --help` directly when using one of those advanced
commands.

### Query Current Settings

Check the current state of all defined tweaks:

```bash
wintweaks query
```

Save results to a JSON file:

```bash
wintweaks query -o profile.json
```

### Apply Tweaks

Apply all defined privacy and security tweaks (requires admin privileges):

```bash
# Run as administrator (Windows)
wintweaks apply
```

If you get an "access denied" error, run the command via PowerShell's elevation helper:

```powershell
.\scripts\run-elevated.ps1 wintweaks apply
```

Preview changes without applying (dry-run):

```bash
wintweaks apply --dry-run
```

### Save/Load Profiles

Save the current state of all tweaks:

```bash
wintweaks save current.json
```

If you get an "access denied" error, run via the elevation helper:

```powershell
.\scripts\run-elevated.ps1 wintweaks save current.json
```

Load a previously saved profile to inspect results:

```bash
wintweaks load current.json
```

### Custom Config

Use a custom tweaks configuration:

```bash
wintweaks query -c /path/to/custom-tweaks.yaml
wintweaks apply -c /path/to/custom-tweaks.yaml
```

### AppX Bloatware Management

List all installed AppX packages:

```bash
wintweaks appx list
```

Filter the list by classification:

```bash
wintweaks appx list --category bloatware
```

Enrich descriptions through the Microsoft Store winget source:

```bash
wintweaks appx list --online --category bloatware
```

List removable bloatware packages (gaming packages like Xbox Game Bar are preserved):

```bash
wintweaks appx bloatware
```

Interactively remove detected bloatware:

```bash
wintweaks appx remove-bloatware
```

Remove all identified bloatware, or one package by name:

```bash
wintweaks appx remove-all
wintweaks appx remove Microsoft.BingNews
```

### Smart Profile Generator

Generate a tailored profile based on your usage patterns. The wizard asks about Copilot, Teams, OneDrive, Office 365, and other features to automatically include or exclude related tweaks:

```bash
# Interactive wizard
wintweaks profile_interactive

# Non-interactive (uses defaults)
wintweaks profile_generate -o my-profile.json
```

### Group Policy Operations

Query GPO settings:

```bash
wintweaks gpo
wintweaks gpo --group security
```

Apply GPO settings:

```bash
wintweaks gpo_apply --group privacy
```

If you get an "access denied" error, run via the elevation helper:

```powershell
.\scripts\run-elevated.ps1 wintweaks gpo_apply --group privacy
```

Generate a policy report:

```bash
wintweaks gpo_report
```

Enumerate registry policies:

```bash
wintweaks gpo_registry
```

## Configuration

Edit `config/tweaks.yaml` to customize the registry keys, GPO settings, and default values. The file uses YAML format with the following structure:

```yaml
tweaks:
  - id: unique_identifier
    description: Human-readable description
    category: privacy|security|performance
    hive: HKEY_LOCAL_MACHINE|HKEY_CURRENT_USER
    subkey: REGISTRY_PATH
    values:
      - name: ValueName
        value: DesiredValue
        type: REG_DWORD|REG_SZ|REG_BINARY
        note: Optional explanation
```

## Included Tweaks

### Privacy (33 tweaks)
- Telemetry control (Basic/Security level and full disable)
- Windows Insider feedback
- Cortana and search indexing
- Activity history
- Personalized ads and content
- Edge telemetry
- OneDrive backup
- Tips, tricks, and suggestions
- Widgets panel
- Copilot
- Search box suggestions
- Scheduled feedback (Siuf)
- Teams auto-start
- Search indexing privacy
- Store telemetry
- Update telemetry
- Cloud content third-party suggestions
- Lock screen camera and slideshow
- RSS feed enclosures and basic auth
- Bluetooth connectivity
- Push notifications on lock screen
- Save zone information for attachments

### Security (76 tweaks)
- SmartScreen for Microsoft Store
- Windows Update telemetry
- PowerShell execution policy
- Defender cloud diagnostics
- Secure Boot enforcement
- SMBv1 protocol disable (server and client, ransomware mitigation)
- Secondary Logon service disable
- Insecure guest logon disable
- Shared access UI disable
- HTTP printing and Web PnP download disable
- Kerberos PKINIT and AES encryption types
- Network selection UI and local user enumeration disable
- Remote assistance "get help" disable
- RPC remote client restriction
- Microsoft account optional sign-in disable
- Application Compatibility Inventory disable
- No autorun, no drive type auto-run, web services disable
- Credential UI admin enumeration disable
- WinRM basic/digest authentication and unencrypted traffic disable (client and service)
- WinRM RunAs disable
- App privacy voice activation above lock and general disable
- Domain PIN logon disable
- Netlogon signing/sealing/strong key requirements
- LanmanWorkstation/LanManServer security signature and null session restrictions
- Restrict anonymous SAM, anonymous, and everyone includes anonymous
- LSA null session fallback and PKU2U online ID disable
- No LM hash and NTLMv2-only compatibility level
- LDAP client integrity
- NTLM minimum client/server security
- Limit blank password use and SCENoApplyLegacyAuditPolicy
- Filter administrator token, UAC consent prompts, installer detection, secure UIA paths, LUA, virtualization
- Disable automatic restart on sign-on
- PowerShell script block logging and transcription
- Early launch driver load policy
- Group Policy minimize connections and non-domain block
- SSL/TLS NIST P-384 elliptic curve
- Installer always-elevated, safe-for-scripting, user control settings

### Performance (25 tweaks)
- Virtual memory optimization
- Hibernation disable
- Network stack optimization
- Windows Search service control
- Update auto-download control
- IP source routing disable (IPv4/IPv6)
- ICMP redirect disable
- NetBT name release on demand disable
- Power plan DC/AC setting indices
- Early launch driver load policy
- Group Policy minimize connections and non-domain block
- SSL/TLS NIST P-384 elliptic curve
- Installer always-elevated, safe-for-scripting, user control settings
- Session inactivity timeout

## Project Structure

```
windows-tweaks/
├── config/
│   └── tweaks.yaml          # Registry/GPO tweak definitions
├── src/windows_tweaks/
│   ├── __init__.py          # Package exports
│   ├── appx.py              # AppX bloatware management
│   ├── cli/                 # Click-based CLI interface
│   ├── core/
│   │   ├── registry.py      # ctypes-based Windows Registry API
│   │   └── gpo.py           # Group Policy operations
│   ├── profile.py           # Smart profile generator
│   └── registry/
│       └── operations.py    # Tweak apply/query/save logic
├── tests/                   # Unit tests
├── docs/                    # Documentation
├── Makefile                 # Dev tooling
└── pyproject.toml           # Package configuration
```

## Development

### Prerequisites

- Python 3.9+
- Windows 10/11 (for execution)

### Setup

```bash
make install
# or
pip install -e ".[dev]"
```

### Running Tests

```bash
make test
# or
pytest tests/
```

### Self-Test Runner (Windows)

On Windows, use the self-test runner to exercise all capabilities and capture output to a log file for debugging:

```powershell
python scripts/self-test.py
# Output goes to wintweaks_selftest.log in the current directory
```

You can skip specific commands with `--skip-commands`:

```powershell
python scripts/self-test.py --skip-commands apply,update
```

The log file captures stdout/stderr for every command, exit codes, and a summary at the end. This is useful for identifying random bugs when running on a fresh Windows installation.

### Linting

```bash
make lint
```

## Safety Warnings

⚠️ **This tool modifies system settings.** Before applying tweaks:

1. **Run as administrator** — Registry and GPO changes require elevated privileges
2. **Use dry-run first** — Always preview with `--dry-run` before applying
3. **Backup your registry** — Export HKLM before making changes
4. **Understand each tweak** — Review the description and note in `config/tweaks.yaml`
5. **Some tweaks may reduce protection** — e.g., disabling Defender cloud diagnostics
6. **Reboot may be required** — Some policy changes take effect after restart

## License

MIT License — see [LICENSE](LICENSE) for details.

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Update documentation
5. Open a pull request

## Disclaimer

This tool is provided as-is for educational and personal use. The authors are not responsible for any issues arising from the use of this software. Always backup your system before making registry or policy changes.
