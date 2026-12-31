# Windows Tweaks

Experimental Windows registry and AppX management with a central service for
the CLI and a future GUI. The previous project, including its uncommitted
changes, is preserved in [`v1/`](v1/); the new project does not import it.

## Install

On Windows 10/11 with Python 3.9 or newer:

```powershell
pip install -e .
wintweaks --help
```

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
wintweaks update --dry-run --output json
wintweaks update
wintweaks update --branch dev --dry-run --output yaml
wintweaks update --branch dev --yes --output json
```

The default branch is `main`; use `--branch dev` for a checkout on `dev`.
The updater never switches branches. `--dry-run` checks revisions without
fetching or changing the checkout. `revisions_differ` means only that the
commits differ, not necessarily that the remote is newer.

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

`apply` removes only exact package names selected during setup, for all users.
AppX listing queries all users and may also require elevation. Removal does not
remove provisioning for future users. On rerun, absent selected apps are
reported as absent; new matches require selection in setup.

**AppX packages and their data are not backed up.** Some removed apps can be
reinstalled from Microsoft Store or a trusted signed package, but availability,
registrations and app data are not guaranteed.

## Service API

```python
from windows_tweaks import TweaksService

service = TweaksService()
choices = service.profile({"use_onedrive": True}, selected_tweak_ids=["privacy_tips_tricks"])
service.save_preferences(choices)  # Saves choices; does not change Windows.
preview = service.apply(dry_run=True)
packages = service.list_appx(category="recommended")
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

Tests use mocked Windows APIs; real Windows validation is still required.
