# Windows Tweaks

<p align="center">
  <img src="src/windows_tweaks/web/brand-icon.png" alt="Windows Tweaks shield logo" width="180">
</p>

Experimental Windows registry, AppX, services, startup, cleanup, and
performance management with a central service shared by the CLI and a modern
desktop GUI. The previous project, including its uncommitted changes, is
preserved in [`v1/`](v1/); the new project does not import it.

## Install

These instructions use PowerShell on Windows 10/11. You need internet access,
Python 3.9 or newer with pip, and Git. The install is currently from a Git
checkout; there is no standalone installer yet. Some installers may request
administrator approval. Running registry changes and restoring backups requires
an elevated terminal.

### 1. Check WinGet

Open PowerShell and run:

```powershell
winget --version
```

If WinGet is not found, install or update
[App Installer from the Microsoft Store](https://apps.microsoft.com/detail/9nblggh4nns1),
then reopen PowerShell and check again. WinGet is included with App Installer
on supported Windows versions (Windows 10 version 1809 or later).

If App Installer is installed but WinGet is still unavailable, Microsoft
recommends registering it for the current user:

```powershell
Add-AppxPackage -RegisterByFamilyName -MainPackage Microsoft.DesktopAppInstaller_8wekyb3d8bbwe
```

Reopen PowerShell and retry `winget --version`. If this fails, or the Store is
unavailable, see Microsoft's [WinGet installation and troubleshooting guide](https://learn.microsoft.com/en-us/windows/package-manager/winget/).
You can also install Python and Git directly using the links below.

### 2. Install Python and Git

Check whether they are already installed:

```powershell
python --version
git --version
```

If Python is missing or older than 3.9, install Python 3.13 with WinGet. If Git
is missing, install Git too:

```powershell
winget install --id Python.Python.3.13 --exact --source winget
winget install --id Git.Git --exact --source winget
```

Reopen PowerShell after installation and run the version checks again. If
`python` opens the Microsoft Store or is not recognized, check Python's PATH
and Windows **Manage app execution aliases**; see
[Microsoft's Python guidance](https://learn.microsoft.com/en-us/windows/dev-environment/python).
Alternatively, install from [python.org](https://www.python.org/downloads/windows/)
(enable the option to add Python to PATH) and [git-scm.com](https://git-scm.com/install/windows).

### 3. Get and install Windows Tweaks

This example checks out `dev`, the branch containing the latest experimental
version. The checkout must remain on disk for the editable installation and
updater to work.

```powershell
Set-Location $HOME
git clone --branch dev https://github.com/nico599/windows-tweaks.git
Set-Location "$HOME\windows-tweaks"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
$env:Path = "$(Resolve-Path .\.venv\Scripts);$env:Path"
wintweaks --help
```

The virtual environment keeps this project's Python packages separate. The pip
command installs the project and its dependencies from the checkout and PyPI.
The PATH change applies only to the current PowerShell window; it does not
change the system PATH or require a change to the PowerShell execution policy.
For each new PowerShell window, change to your checkout and run the `$env:Path`
line again before using `wintweaks`. Use the actual checkout path if it is not
under your home directory. If `pip` is missing from the environment, run
`.\.venv\Scripts\python.exe -m ensurepip --upgrade` and retry the install.

For registry changes or backup restoration, open PowerShell **as administrator**
and change to the existing checkout and run the `$env:Path` line again. If
elevation uses a different account, ensure that account can access the
checkout and Python; HKCU changes apply to the account running the elevated
terminal.

## Desktop GUI preview

The Python desktop application is an early preview backed by the same service
as the CLI. Setup saves preferences without making system changes; saving it
selects all unprotected registry defaults, replacing earlier registry selections.
Registry and Apps require saved setup choices.

The GUI uses a consistent Material-inspired layout with a grouped navigation
drawer, page-level feedback, setup and overview cards, and persistent primary
actions. Segoe UI or Segoe UI Variable is used when available, with native
sans-serif fallbacks; technical registry values use Cascadia Mono or an
available monospace fallback.

Use **Open Registry** or **Open Apps** from the overview. The Apps workspace
uses identity cards with localized manifest names and descriptions. Choices are
limited to **Keep**, **Mark for removal**, and **Always keep**. Marking an app
does not remove it; the bottom review action previews only marked apps, and the
confirmation names the exact removal command, such as **Remove 2 apps**.

App cards intentionally avoid process, CPU, memory, and package-directory
measurements. The screen stays focused on package identity, publisher, installed
state, classification, and the Keep / Mark for removal / Always keep decision.
First-seen and last-seen history are not collected.

Registry tables use human-readable tweak descriptions, while the details card
contains raw paths and technical values. Selecting a registry row applies its
whole tweak, which may contain multiple values. Known registry options include
their source; otherwise the editor accepts an advanced JSON value without
claiming to know its meaning.
Registry backups can be restored in full. Applying or restoring requires
administrator privileges; HKCU refers to the account running the GUI. A
registry apply creates a backup, but restoring a backup does not create another
backup. AppX removal
affects all users and does not back up apps or their data.

The **Registry backups** workspace supports restore, portable ZIP export, and
validated import. Importing copies a backup into the local backup store but does
not restore registry values. The **Audit log** workspace records successful and
failed operations, affected identifiers and counts, and backup/cleanup results.
It deliberately excludes raw registry values, command output, credentials, and
paths to user application data. The same local log is available with
`wintweaks audit list`.

Native backups are stored outside the elevated user's profile on Windows at
`%ProgramData%\Windows Tweaks\backups`. Set `WT_BACKUP_DIR` to override the
location. The newest 20 complete backups are retained by default; set the
`WT_BACKUP_LIMIT` environment variable to another positive integer. Expiration
runs after native backup creation and validated imports. Backup entries show
creation time, native/imported/legacy origin, value count, completeness, and
path.

The Apps view inspects package manifests, install footprint, current-account
AppData footprint, capabilities, dependencies, entry points, and per-user
install state. Listing apps for all users may require elevation. Failures are
shown in the page status or operation result.
Batch processing remains a placeholder.

When you close the GUI during an operation, it remains open until the operation
finishes so that reads and changes are not left running in the background.
Each AppX PowerShell command can take up to two minutes.

Table colors highlight failures, protections, differences or pending changes,
and already-set values or present backup files. Failure takes precedence over
protection, which takes precedence over other statuses. Colors do not imply
that a change is selected or safe, and the text columns remain authoritative.

After installing the project as described above, start the GUI from the
checkout in PowerShell:

```powershell
python -m windows_tweaks.web_gui
```

You can also use `wintweaks-gui` after reinstalling the editable package. The
desktop frontend is built from Lit web components and hosted in the native
Microsoft Edge WebView2 window. The production application does not require
Node.js; Node, Lit, and esbuild are only used when rebuilding the checked-in web
assets with `npm --prefix ui run build`. `wintweaks-gui-tk` remains available as
the legacy Tkinter fallback.

The GUI requires administrator privileges. On Windows, a standard launch requests
elevation with the Windows UAC prompt and starts one elevated GUI process. If the
prompt is declined or elevation cannot be started, the original process exits
without changing the system. CLI commands that mutate the registry or remove
apps do not attempt console elevation; `apply` and `backups restore` fail
immediately and ask for an Administrator terminal. `apply --dry-run`, queries,
setup, decisions, and other read-only operations do not require elevation.

## Services

The Services workspace inventories installed Windows services separately from
maintenance. It shows localized descriptions, current state, startup mode,
delayed-auto state, and dependencies. Search and state filters narrow the list;
select a row to inspect its full details. Start, Stop, Enable, and Disable
actions remain explicit and are protected by the user's feature preferences.

## Startup

The Startup workspace inventories startup behavior without changing anything
during a read:

- Registry Run entries for the current and local-machine account
- Startup-folder shortcuts
- Scheduled tasks triggered at boot or logon

Registry startup entries can be disabled and restored reversibly. Task Scheduler
entries can be enabled or disabled through Task Scheduler itself. Startup-folder
shortcuts are atomically renamed in place while disabled, remain visible in the
inventory, and are restored only after hash and size verification.

## Cleanup

The Cleanup workspace presents each Windows-owned cleanup category as a
reviewable card rather than a table row:

- User and Windows temporary files older than seven days
- Crash dumps older than seven days
- The current elevated account's Recycle Bin
- The Delivery Optimization download cache when Windows exposes its cleanup
  command

The page also offers read-only AppData inspection for the largest Local,
LocalLow, and Roaming application folders plus known regenerable caches for
Edge, Chrome, DirectX, Discord, Visual Studio Code, and Windows Error Reporting.
Generic application data is never treated as disposable.

Every cleanup operation is reviewed first, excludes recent temporary files, and
skips files that remain locked.

Windows does not provide a trustworthy global definition of an orphaned or
"dead" registry key. The Startup workspace therefore validates known references
instead of claiming to clean arbitrary registry data. Broken startup commands
are shown as review evidence; registry keys are not deleted merely because a
target file is missing. Download folders, generic application data, and
unrecognized registry keys remain inspect-only.

## Performance

The Performance navigation group contains Visual effects, Power & sleep,
Services, Startup, and Cleanup. Visual effects use `SystemParametersInfoW` for
reversible, user-scoped rendering controls. Power & sleep uses native
`powercfg` data to expose the active plan and AC/DC display, sleep, and
hibernate timeouts.

The separate service inventory is informed by the service-review approach used by
[Black Viper Service Configurations](http://www.blackviper.com/) and
[Madbomb122's BlackViperScript](https://github.com/madbomb122/BlackViperScript):
show current versus proposed state, distinguish delayed automatic startup,
preview minimum changes, preserve backups, and never change service state
implicitly. Those historical configurations target Windows 10 through the
April 2018 Update, so their startup recommendations are not imported or
applied. Before any future recommendation is offered, it must be reviewed
against the current Windows version, edition, service dependencies, and
documented purpose. The upstream project notes that the service configurations
are public domain; Madbomb122's script is MIT licensed with its attribution
notice preserved in the linked source.

Desktop performance registry tweaks remain available in the Registry workspace
and through the existing `query --reg`, `decisions registry`, and `apply`
commands.

CLI examples:

```powershell
wintweaks maintenance startup list
wintweaks services list
wintweaks maintenance startup set disable "registry:HKCU:Example"
wintweaks maintenance startup set enable "registry:HKCU:Example"
wintweaks maintenance cleanup list
wintweaks maintenance cleanup run old-user-temp old-crash-dumps
wintweaks backups export "BACKUP_PATH" registry-backup.zip
wintweaks backups import registry-backup.zip
wintweaks audit list
```
The primary GUI uses Microsoft Edge WebView2. End users do not need Node.js.
The legacy Tkinter fallback can be launched with `wintweaks-gui-tk`; if Tkinter
is missing from that optional fallback, modify or reinstall Python with the
**tcl/tk and IDLE** component enabled. No Rust or C++ build tools are needed.
This still requires Python: a standalone Windows installer has not been created.

## Release security checks

Releases can be verified locally without CI or compilation. From a clean,
tagged checkout run:

```powershell
python scripts/release_check.py --tag vX.Y.Z
```

The procedure blocks on test failures or known vulnerable runtime/release-tool
dependencies, builds and validates the wheel/source package, writes a CycloneDX
SBOM, records exact resolved dependencies, and produces SHA-256 checksums. See
[the release procedure](docs/release-process.md) and [security policy](SECURITY.md).

## First-run choices

```powershell
wintweaks setup
```

Setup asks about Microsoft 365 / Office, OneDrive, Teams, Windows Search,
Windows Update, Copilot, and gaming. The default is to preserve each feature;
interactive setup selects all enabled registry tweaks not protected by those
answers. There is no separate vetted recommendation list. You can also select
optional AppX recommendations or individual apps; apps are not selected
automatically. Setup shows the selection count and asks before saving; it does
not apply registry changes or remove apps.

The enabled catalogue includes entries described as affecting camera access,
Microsoft account sign-in and Defender cloud features. Their effects are not
all verified and protections cannot identify every dependency. Review the
selected changes with `wintweaks query` before applying them.

Setup is required before other management commands, including AppX listing and
backup restoration. `wintweaks update`, `--help` and `--version` remain
available without setup. Existing saved selections do not change automatically.
Completing interactive setup again replaces the registry selection with the
current enabled, unprotected defaults; previously selected apps can be kept
or cleared. Choices are stored in
`~/.config/windows-tweaks/refactor/preferences.json`, or in `WT_STATE_DIR`
when set.

For Windows Update, setup asks whether you want automatic downloads with
notification before installation. Answering yes selects this tool's enabled
update-related registry tweaks, subject to other protections; no keeps them
protected. Setup does not apply changes, and other policies may affect the
result. In saved and JSON preferences, `use_windows_update` remains a
protection flag: `true` means protected, `false` means available for selection.

The banner and `--version` display an environment label, which defaults to
`dev`. Set `WT_ENV` to another label when running in a different environment;
the label does not change behavior or automatically detect the Git branch.

For automation, `wintweaks setup --from choices.json --output json` validates and
saves a complete, explicitly supplied choices document without adding registry
defaults. Its shape is:

```json
{
  "version": 1,
  "preferences": {
    "use_office_365": true,
    "use_onedrive": true,
    "use_teams": true,
    "use_windows_search": true,
    "use_windows_update": true,
    "use_copilot": true,
    "use_xbox": true
  },
  "selected_tweak_ids": [],
  "selected_appx_names": []
}
```

Machine-readable output never runs interactive prompts. Setup requires
`--from` with machine-readable output; management commands require saved
choices first.

## Updating

The updater supports an editable installation (`pip install -e .`) from the
root of an official Git checkout. Git, pip and network access to the official
origin are required. The checkout must already be on the branch requested:

```powershell
wintweaks update --branch dev --dry-run --output json
python -m windows_tweaks.cli update --branch dev
python -m windows_tweaks.cli update --branch dev --yes --output json

# For a checkout on main:
wintweaks update --dry-run --output yaml
python -m windows_tweaks.cli update
```

The default branch is `main`; use `--branch dev` for a checkout on `dev`.
The updater never switches branches. `--dry-run` checks revisions without
fetching or changing the checkout. `revisions_differ` means only that the
commits differ, not necessarily that the remote is newer.

When running in a terminal, text output includes a concise update notice once
per day after a read-only current-branch check. The desktop GUI performs the
same check in the background and shows a non-blocking badge. No update is
downloaded or installed automatically. Set `WT_UPDATE_CHECK=0` to disable these
read-only notices; the explicit `wintweaks update` command remains available.

Registry choices now carry applicability metadata learned from the Win11Debloat
and RyTuneX catalogue patterns: risk, evidence confidence, Windows build range,
restart requirement, mutually exclusive choice group, and whether setup selects
the choice by default. New caution/cosmetic and build-gated choices are opt-in.
After an apply, changed values are read back for verification, and results mark
whether a registry backup is available for rollback.

AppX removals remain non-reversible. The Audit log identifies removed package
names and scope but does not claim a rollback. Reinstallation must use a
trusted package source and cannot guarantee app data recovery.

On Windows, run updates through `python -m windows_tweaks.cli` as shown above.
The `wintweaks.exe` launcher can be locked while running, preventing pip from
refreshing the installation; the updater refuses to proceed from that launcher
before changing the checkout. Dry-run still works from either entry point.
Text output reports progress and results concisely; add `--verbose` for
installer diagnostics.

An update requires confirmation (or `--yes`, which is required for JSON/YAML
when changes are pending), a clean checkout with no untracked files, and a
fast-forward to the checked remote commit. Ignored files that would be
overwritten are protected too. The checkout and remote are rechecked before
the update. The updater then refreshes the editable installation using pip.
If Git succeeds but pip fails, the error reports the advanced commit and a
command to retry the pip install; the checkout is not silently rolled back.
User preferences and backups are not removed.

Non-editable and frozen installations are not modified: update them through
their package manager. No package-specific self-updater is provided yet; a
future packaging system must define its own update mechanism rather than
overwriting a running installation. Git and pip behavior on Windows has not
yet been verified on a real Windows machine.

## Query and apply

Query and apply use the registry tweaks and exact AppX package names saved in
setup.

```powershell
wintweaks query
wintweaks query --reg
wintweaks query --appx
wintweaks query --reg --appx --details
wintweaks query --reg --appx --output json
wintweaks query --appx --output yaml
wintweaks apply --dry-run --output json
wintweaks apply --dry-run --output yaml
wintweaks apply
wintweaks apply --execute --output json
wintweaks apply --tweak privacy_widgets --dry-run
wintweaks apply --app Microsoft.BingNews --dry-run
wintweaks profile --file profile.json

# Inspect and restore a backup.
wintweaks backups list
wintweaks backups restore "PATH-TO-BACKUP"
```

`query` and `apply --dry-run` preview both kinds of change without writing.
`query --reg` reads every enabled registry tweak, including unselected and
preference-protected tweaks. `differs` means a value is missing or its data or
type differs; it does not select or authorize a change. Selected changes in
the normal query or apply preview use `pending`. Disabled tweaks are listed
as skipped and are not read.

`query --appx` inspects all installed AppX packages, including protected and
unselected packages. Terminal output shows compact tables and counts; add
`--details` for one registry value table (including paths, current and
configured values, status, selection and protection), or one AppX table with
full package metadata, manifests and selected-removal status.
AppX manifests are not read in the compact view. Manifest errors are reported
per package and result in a nonzero exit code when manifests are requested.
Use both flags together to inspect both. AppX inventory and manifests for other
users may require an elevated terminal.

Commands default to `--output text`; use `--output json` or `--output yaml`
for machine-readable output without a banner. For query, both formats return
full data, including AppX manifests. Profile exports via `--file` are JSON
regardless of the displayed output format. The old `--json` option and
`profile --output PATH` have been replaced by `--output json` and
`profile --file PATH`, respectively.

Text apply previews and outcomes show tables; JSON and YAML provide structured
results. Apply previews show the details being changed.
`apply` shows the preview and asks for confirmation, then backs up registry
values before applying registry changes and removing selected apps. If nothing
is selected, it reports that no changes were made without asking for confirmation.
Use `--execute`, `--yes`, or `--y` to confirm non-interactively; JSON and YAML
output require one of these flags when there are changes to apply. Backup
restoration similarly requires `--yes` with machine-readable output.
The structured result has separate `registry` and `appx` sections. If the preview
changes before apply, the operation stops and must be reviewed again.
Repeated `--tweak ID` and `--app NAME` options apply only the supplied items,
not the other saved selections. They can be combined with each other, but not
with `--profile`. App names must be exact.

Run apply and restore in an elevated terminal. HKCU belongs to the account
running that terminal; if elevation uses another administrator account, its
HKCU is used instead. `--config PATH` selects a custom tweaks YAML file.
Disabled tweaks are skipped and reported. `--profile PATH` can specify an
explicit registry selection; selected AppX names still come from setup. Query
and apply require setup and enforce the saved keep preferences. Known matching Office, OneDrive, Teams, Search,
Windows Update, Copilot, and gaming settings are protected when you choose to
keep those features. These safeguards cannot identify every possible
dependency; review the catalogue descriptions, registry values and notes.
To use a custom selection, supply a choices file with `setup --from` or a
registry profile with `query --profile` / `apply --profile`. The Windows Update
option that sets `AUOptions` to `3`
means automatic download and notification before installation, as documented
by [Microsoft](https://learn.microsoft.com/en-us/windows/deployment/update/waas-wu-settings#configuring-automatic-updates-by-editing-the-registry).

Before any registry writes, apply captures the existing values, types, and
missing values in a validated backup. If preflight or backup creation fails,
no changes begin. If a registry write fails, app removal is skipped; registry
changes can be partial and the backup is reported. AppX failures can also be
partial. Already-correct registry values and absent selected apps are reported
without treating them as failures. Apply reports individual registry values as
applied, already set, failed, or skipped. Each apply with selected registry tweaks
creates a backup, even if they are already set. A preview has no backup yet,
and no registry backup is created when no registry tweaks are selected. AppX apps
and data are never backed up. Backups are stored under
`~/.config/windows-tweaks/refactor/backups`, or under `WT_STATE_DIR/backups`
when that environment variable is set. Restore is not atomic, and newly
created empty keys may remain. Group Policy may later override restored
values. Old project backup formats are not supported.

## AppX

```powershell
wintweaks appx list --category recommended
wintweaks appx list --output json
wintweaks appx list --category selected
```

[`appx-safe-removal.yaml`](src/windows_tweaks/data/appx-safe-removal.yaml)
contains optional recommendation patterns. Patterns may match multiple apps
from a publisher or with a shared name; review the matches before selecting
them. Its `review` section matches installed `Microsoft.*` packages for
individual review; these are not removal recommendations. This does not match
every Microsoft package name. Both sections match
case-insensitively **only against packages actually installed**. Nothing is
removed automatically: setup shows recommendations and asks whether to select
them. Office Hub and other useful apps are not classified as safe to remove;
saved keep preferences and the bundled/local system-protection patterns take
precedence over recommendations. Protection lists cannot identify every app
you may need, so review each app before selecting it.

`apply` removes exact package names selected during setup or explicitly supplied
with `--app`, for all users.
AppX listing queries all users and may also require elevation. Removal does not
remove provisioning for future users. On rerun, absent selected apps are
reported as absent; new matches require selection in setup.

**AppX packages and their data are not backed up.** Some removed apps can be
reinstalled from Microsoft Store or a trusted signed package, but availability,
registrations and app data are not guaranteed.

## Individual and bulk decisions

These commands save choices only; they do not change the registry or remove
apps. Pass multiple IDs or exact package names for bulk decisions. Add
`--output json` or `--output yaml` for structured results.

```powershell
wintweaks decisions registry deselect privacy_widgets privacy_copilot
wintweaks decisions registry select privacy_widgets
wintweaks decisions value perf_update_autodownload AUOptions --value 2
wintweaks decisions value perf_update_autodownload AUOptions --reset
wintweaks decisions appx protect Microsoft.BingNews
wintweaks decisions appx unprotect Microsoft.BingNews
wintweaks decisions appx recommend Microsoft.BingNews
wintweaks decisions appx unrecommend Microsoft.BingNews
wintweaks decisions appx select Microsoft.BingNews
wintweaks decisions appx deselect Microsoft.BingNews
```

The `value` option takes JSON matching the configured registry type; strings
must be JSON-quoted. Inspect `query --reg --output json` for value names,
documented options and sources. Metadata is currently available for AUOptions;
other values may not have documented choices. Overrides are per tweak and value;
reset returns to the shipped or custom configuration, not necessarily Windows'
default. Existing keep preferences still prevent protected changes.

Personal AppX protection and safe-to-remove recommendations are stored in the
saved choices, separately from the shipped catalogue. Recommendations never
select or remove an app. Protecting an app also clears its personal recommendation
and removal selection. Removing a personal classification does not override
bundled recommendations, built-in protection, or keep preferences.

## Service API

```python
from windows_tweaks import TweaksService

service = TweaksService()
choices = service.profile({"use_onedrive": True}, selected_tweak_ids=["privacy_tips_tricks"])
service.save_preferences(choices)  # Saves choices; does not change Windows.
preview = service.apply(dry_run=True)
packages = service.list_appx(category="recommended")
service.decide_appx(["Microsoft.BingNews"], "protect")
service.select_registry(["privacy_widgets"], False)
```

Methods return JSON-compatible dictionaries; operational errors raise
exceptions, while per-item failures appear in `results`. Binary registry data
is represented as `{"encoding": "base64", "data": "..."}`. A GUI must run
with appropriate Windows permissions to make changes. Use `list_tweaks()` and
`list_appx()` to build a first-run UI, then pass the user's explicit choices
to `profile()` and `save_preferences()`.

The updater is also available separately for a future GUI:

```python
from windows_tweaks.update import check_update, update

status = check_update("main")  # Display the result for review.
result = update("main", expected=status)  # Only after the user confirms.
```

These functions return JSON-compatible dictionaries and raise `UpdateError`
on failure. `update` rechecks the supplied status before making changes.

The new project intentionally excludes the previous GPO, diagnostics,
legacy aliases, and report-import features. Its Windows behavior has not yet
been verified on a real Windows machine.

## Tests

```text
python -m pytest
```

Tests use mocked Windows APIs; GUI interaction tests require Tkinter and a
display and are skipped if either is unavailable. Real Windows validation is
still required.
