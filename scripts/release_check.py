#!/usr/bin/env python3
"""Run the local release verification procedure."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import venv
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional


ROOT = Path(__file__).resolve().parents[1]


class ReleaseCheckError(RuntimeError):
    pass


def run(
    args: List[str],
    *,
    cwd: Path = ROOT,
    capture: bool = False,
    check: bool = True,
) -> subprocess.CompletedProcess:
    print("+", " ".join(args))
    result = subprocess.run(
        args,
        cwd=cwd,
        text=True,
        capture_output=capture,
        check=False,
    )
    if check and result.returncode:
        raise ReleaseCheckError(
            f"Command failed with exit code {result.returncode}: {' '.join(args)}"
        )
    return result


def executable(environment: Path, name: str) -> str:
    scripts = environment / ("Scripts" if os.name == "nt" else "bin")
    suffix = ".exe" if os.name == "nt" else ""
    return str(scripts / f"{name}{suffix}")


def environment_python(environment: Path) -> str:
    return executable(environment, "python")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def git(*args: str) -> str:
    return run(["git", *args], capture=True).stdout.strip()


def freeze(
    python: str,
    output: Path,
    *,
    exclude_bootstrap: bool = False,
) -> List[str]:
    result = run([python, "-m", "pip", "freeze", "--all"], capture=True)
    bootstrap = {"pip", "setuptools", "wheel"}
    lines = sorted(
        line for line in result.stdout.splitlines()
        if line
        and not line.casefold().startswith("windows-tweaks")
        and "#egg=windows_tweaks" not in line.casefold()
        and not (
            exclude_bootstrap
            and line.split("==", 1)[0].casefold() in bootstrap
        )
    )
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines


def audit(
    audit_python: str,
    requirements: Path,
    json_output: Path,
    sbom_output: Optional[Path] = None,
    service: str = "pypi",
) -> None:
    common = [
        audit_python,
        "-m",
        "pip_audit",
        "--requirement",
        str(requirements),
        "--no-deps",
        "--disable-pip",
        "--strict",
        "--progress-spinner",
        "off",
        "--vulnerability-service",
        service,
    ]
    audit_result = run(
        [*common, "--format", "json", "--output", str(json_output)],
        capture=True,
        check=False,
    )
    if audit_result.returncode:
        if json_output.exists():
            raise ReleaseCheckError(
                f"Known dependency vulnerabilities blocked the release. "
                f"Review {json_output}."
            )
        detail = (audit_result.stderr or audit_result.stdout).strip()
        raise ReleaseCheckError(
            f"Dependency collection/audit failed: {detail}"
        )
    if sbom_output is not None:
        run([*common, "--format", "cyclonedx-json", "--output", str(sbom_output)])


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tag",
        help="Expected release tag. Defaults to the exact tag on the current commit.",
    )
    parser.add_argument(
        "--allow-dirty",
        action="store_true",
        help="Allow a dirty checkout. Intended only for validating this script.",
    )
    parser.add_argument(
        "--allow-untagged",
        action="store_true",
        help="Allow an untagged commit. Intended only for pre-release validation.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if os.name != "nt":
        base_library = str(Path(sys.base_prefix) / "lib")
        os.environ["LD_LIBRARY_PATH"] = os.pathsep.join(
            value for value in (base_library, os.environ.get("LD_LIBRARY_PATH")) if value
        )
    dirty = git("status", "--porcelain", "--untracked-files=normal")
    if dirty and not args.allow_dirty:
        raise ReleaseCheckError("The release checkout must be clean.")

    commit = git("rev-parse", "HEAD")
    exact_tag = run(
        ["git", "describe", "--tags", "--exact-match", "HEAD"],
        capture=True,
        check=False,
    )
    exact_tag_name = exact_tag.stdout.strip() if exact_tag.returncode == 0 else ""
    tag = args.tag or exact_tag_name
    if args.tag and git("rev-list", "-n", "1", args.tag) != commit:
        raise ReleaseCheckError(f"Release tag {args.tag!r} does not point to HEAD.")
    if tag:
        package_metadata = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        version_match = re.search(
            r'(?m)^version\s*=\s*"([^"]+)"\s*$',
            package_metadata,
        )
        if not version_match:
            raise ReleaseCheckError("Could not read the version from pyproject.toml.")
        package_version = version_match.group(1)
        if tag.removeprefix("v") != package_version:
            raise ReleaseCheckError(
                f"Tag {tag!r} does not match package version {package_version!r}."
            )
    if not tag and not args.allow_untagged:
        raise ReleaseCheckError("Release the exact tagged commit; use --allow-untagged only to validate.")

    if not tag.startswith("v") and tag:
        print(f"Warning: release tag {tag!r} does not use the vX.Y.Z convention.")

    dist = ROOT / "dist"

    with tempfile.TemporaryDirectory(prefix="windows-tweaks-release-") as temporary:
        temporary_path = Path(temporary)
        tools = temporary_path / "tools"
        runtime = temporary_path / "runtime"
        staged = temporary_path / "dist"
        staged.mkdir()
        venv.EnvBuilder(with_pip=True, clear=True).create(tools)
        venv.EnvBuilder(with_pip=True, clear=True).create(runtime)
        tools_python = environment_python(tools)
        runtime_python = environment_python(runtime)

        for python in (tools_python, runtime_python):
            run([python, "-m", "pip", "install", "--upgrade", "pip"])
        run([
            tools_python,
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--requirement",
            str(ROOT / "requirements-release-tools.txt"),
        ])
        run([
            tools_python,
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--editable",
            f"{ROOT}[dev]",
        ])
        run([tools_python, "-m", "pytest", "-vv"])
        run([
            tools_python,
            "-m",
            "build",
            "--sdist",
            "--wheel",
            "--no-isolation",
            "--outdir",
            str(staged),
        ])
        run([
            tools_python,
            "-m",
            "twine",
            "check",
            *(str(path) for path in sorted(staged.iterdir())),
        ])

        wheels = list(staged.glob("*.whl"))
        if len(wheels) != 1:
            raise ReleaseCheckError(f"Expected one wheel, found {len(wheels)}.")
        run([runtime_python, "-m", "pip", "install", str(wheels[0])])

        runtime_requirements = staged / "requirements-runtime.txt"
        tool_requirements = staged / "requirements-release-tools-resolved.txt"
        runtime_dependencies = freeze(
            runtime_python, runtime_requirements, exclude_bootstrap=True
        )
        tool_dependencies = freeze(tools_python, tool_requirements)

        audit(
            tools_python,
            runtime_requirements,
            staged / "vulnerability-runtime.json",
            staged / "sbom-runtime.cdx.json",
        )
        audit(
            tools_python,
            runtime_requirements,
            staged / "vulnerability-runtime-osv.json",
            service="osv",
        )
        audit(
            tools_python,
            tool_requirements,
            staged / "vulnerability-release-tools.json",
        )
        audit(
            tools_python,
            tool_requirements,
            staged / "vulnerability-release-tools-osv.json",
            service="osv",
        )

        packages = sorted(
            (
                {"file": path.name, "sha256": sha256(path), "size_bytes": path.stat().st_size}
                for path in staged.iterdir()
                if path.suffix in (".whl", ".gz")
            ),
            key=lambda item: item["file"],
        )
        report = {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "tag": tag or None,
            "commit": commit,
            "python": sys.version.split()[0],
            "tests": "passed",
            "vulnerability_runtime": "no known vulnerabilities",
            "vulnerability_release_tools": "no known vulnerabilities",
            "vulnerability_services": ["pypi", "osv"],
            "runtime_dependencies": runtime_dependencies,
            "release_tool_dependencies": tool_dependencies,
            "artifacts": packages,
        }
        (staged / "release-report.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        checksums = "\n".join(
            f"{item['sha256']}  {item['file']}" for item in packages
        ) + "\n"
        (staged / "SHA256SUMS").write_text(checksums, encoding="utf-8")
        staged_local = ROOT / ".dist-next"
        if staged_local.exists():
            shutil.rmtree(staged_local)
        shutil.copytree(staged, staged_local)
        if dist.exists():
            shutil.rmtree(dist)
        staged_local.rename(dist)

    print(f"\nRelease verification complete. Artifacts: {dist}")
    print("Sign the release tag and SHA256SUMS outside this script.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ReleaseCheckError as exc:
        print(f"Release blocked: {exc}", file=sys.stderr)
        raise SystemExit(1)
