#!/usr/bin/env python3
"""Convert refresh-appx-inventory.ps1 JSON into the static YAML inventory."""

import argparse
import json
from pathlib import Path

import yaml


def convert(source: Path, destination: Path) -> int:
    data = json.loads(source.read_text(encoding="utf-8"))
    packages = data.get("Packages", [])
    if not isinstance(packages, list):
        raise ValueError("AppX inventory JSON must contain a Packages list")

    normalized = []
    for package in packages:
        if not isinstance(package, dict) or not package.get("Name"):
            continue
        normalized.append(
            {
                "name": package["Name"],
                "package_full_name": package.get("PackageFullName", ""),
                "publisher": package.get("Publisher", ""),
                "publisher_id": package.get("PublisherId", ""),
                "version": package.get("Version", ""),
                "architecture": package.get("Architecture", ""),
                "install_location": package.get("InstallLocation", ""),
                "status": package.get("Status", ""),
                "is_framework": package.get("IsFramework", False),
                "is_resource_package": package.get("IsResourcePackage", False),
                "is_bundle": package.get("IsBundle", False),
                "is_development_mode": package.get("IsDevelopmentMode", False),
                "is_partially_staged": package.get("IsPartiallyStaged", False),
                "manifest_display_name": package.get("ManifestDisplayName", ""),
                "manifest_description": package.get("ManifestDescription", ""),
                "manifest_logo": package.get("ManifestLogo", ""),
                "applications": package.get("Applications", []),
                "dependencies": package.get("Dependencies", []),
            }
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        yaml.safe_dump(
            {
                "source": "Windows AppX manifest refresh",
                "generated_at": data.get("GeneratedAt", ""),
                "packages": normalized,
            },
            sort_keys=False,
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    return len(normalized)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    count = convert(args.source, args.destination)
    print(f"Wrote {count} AppX package records to {args.destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
