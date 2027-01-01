# Security policy

## Reporting

Do not publish exploitation details, sensitive registry data, or credentials in
a public issue. Use GitHub's private vulnerability reporting feature if enabled
for the repository. Otherwise contact the repository owner privately and include:

- affected version and Windows version
- reproduction steps
- expected and actual behavior
- potential impact
- whether exploitation is known

## Release gate

A release must come from a clean commit and pass:

```powershell
python scripts/release_check.py --tag vX.Y.Z
```

The procedure runs the full test suite, builds wheel/source artifacts, validates
package metadata, resolves exact runtime dependencies, audits runtime and
release-tool dependencies with `pip-audit` against both PyPI and OSV advisories,
and generates a CycloneDX SBOM.
Any known dependency vulnerability or collection failure blocks the release.

The script does not sign artifacts. Sign the verified Git tag and `SHA256SUMS`
with an identity controlled by the release owner.

## Supported versions

Only the latest release branch is intended to receive security fixes unless a
different support period is stated in release notes.
