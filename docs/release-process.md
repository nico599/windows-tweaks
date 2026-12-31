# Local release procedure

This project is pure Python. A successful release does not require compilation
or a paid CI runner.

## Prerequisites

- Windows for the final Windows smoke test
- Python 3.9 or newer
- Git
- Internet access for building and the vulnerability advisory query
- A signing identity controlled by the release owner

## Release

1. Update the version and changelog on a dedicated release commit.
2. Run Windows smoke tests for registry query, AppX inventory, elevation, backup
   creation, and backup restoration.
3. Confirm the checkout is clean and the intended Python patch release is still
   supported.
4. Create the intended annotated or signed version tag.
5. Run:

   ```powershell
   python scripts/release_check.py --tag vX.Y.Z
   ```

6. Review:
   - `dist/release-report.json`
   - `dist/vulnerability-runtime.json`
   - `dist/vulnerability-runtime-osv.json`
   - `dist/vulnerability-release-tools.json`
   - `dist/vulnerability-release-tools-osv.json`
   - `dist/sbom-runtime.cdx.json`
   - `dist/SHA256SUMS`
7. Stop if either PyPI or OSV `pip-audit` reports any known vulnerability. Upgrade or replace the
   dependency, rerun the complete gate, and only use a documented exception
   after an explicit risk review.
8. Sign the Git tag and `dist/SHA256SUMS`.
9. Publish the signed tag, source archive, wheel, checksum manifest/signature,
   release report, SBOM, and vulnerability reports.
10. Install the published wheel into a new virtual environment and run a final
    `wintweaks --version` and read-only inventory check.

## Security incident

1. Acknowledge the report privately.
2. Pause release and updater distribution.
3. Determine affected versions and whether execution, privilege, registry,
   AppX, service, backup, or file data is exposed.
4. Preserve evidence and contain the affected artifact.
5. Add a regression test and prepare a focused fix.
6. Run the complete release gate.
7. Publish affected versions, impact, workaround, fixed version, checksums, and
   recovery guidance.
8. Record the cause and improve the relevant release or runtime control.

Registry values, credentials, usernames, command output, and personal paths must
not be copied into public advisories.
