# CLI command audit

The primary command surface focuses on privacy, security, and performance
workflows. Specialized commands remain available for compatibility, but are
hidden from the default help output unless their underlying operation is a
daily workflow.

| Command area | Classification | Decision |
| --- | --- | --- |
| `apply`, `query` | Primary workflow | Keep visible |
| `profile-interactive`, `profile-generate` | Primary workflow | Keep visible |
| `save`, `load` | Primary workflow | Keep visible |
| `update` | Primary workflow | Keep visible |
| `gpo`, `gpo-apply`, `gpo-report`, `gpo-registry` | Advanced/underlying implementation | Hidden; retain compatibility |
| `appx-list-all`, `appx-list-bloatware`, `appx-remove`, `appx-remove-all` | Advanced/underlying implementation | Hidden; retain compatibility |
| `state` and subcommands | Backup and maintenance | Visible; retain compatibility |
| `help`, `version` | Utility | Keep visible |
