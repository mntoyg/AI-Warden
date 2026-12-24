"""Print retained Trivy paths for selected bundled-agent dependencies."""

from __future__ import annotations

import json
import sys
from pathlib import Path


TARGET_PACKAGES = frozenset({"setuptools", "soupsieve", "tar"})


def trivy_results(report: object) -> list[dict[str, object]]:
    if not isinstance(report, dict):
        raise ValueError("Trivy report must be an object")
    results = report.get("Results")
    if not isinstance(results, list):
        raise ValueError("Trivy Results must be a list")
    checked_results: list[dict[str, object]] = []
    for result in results:
        if not isinstance(result, dict):
            raise ValueError("Trivy result entries must be objects")
        checked_results.append(result)
    return checked_results


def render_inventory(report: object) -> list[str]:
    lines: list[str] = []
    for result in trivy_results(report):
        packages = result.get("Packages")
        if packages is None:
            continue
        if not isinstance(packages, list):
            raise ValueError("Trivy Packages must be a list")
        for package in packages:
            if not isinstance(package, dict):
                raise ValueError("Trivy package entries must be objects")
            name = package.get("Name")
            if not isinstance(name, str):
                raise ValueError("Trivy package name must be a string")
            if name not in TARGET_PACKAGES:
                continue
            version = package.get("Version")
            if not isinstance(version, str):
                raise ValueError("target Trivy package lacks a version")
            file_path = package.get("FilePath")
            installed_files = package.get("InstalledFiles")
            if installed_files is None:
                installed_files = []
            if not isinstance(installed_files, list) or not all(
                isinstance(path, str) for path in installed_files
            ):
                raise ValueError("target Trivy installed files must be a list of strings")
            paths = [path for path in [file_path, *installed_files] if isinstance(path, str) and path]
            metadata_paths = [
                path for path in paths if ".dist-info/" in path or ".egg-info/" in path
            ]
            display_path = next(iter(metadata_paths or paths), "unknown")
            target = result.get("Target")
            display_target = target if isinstance(target, str) and target else "unknown"
            lines.append(
                "agent dependency inventory: "
                f"package={name} version={version} target={display_target} file={display_path}"
            )
    return lines


def render_findings(report: object) -> list[str]:
    lines: list[str] = []
    for result in trivy_results(report):
        vulnerabilities = result.get("Vulnerabilities")
        if vulnerabilities is None:
            continue
        if not isinstance(vulnerabilities, list):
            raise ValueError("Trivy Vulnerabilities must be a list")

        for vulnerability in vulnerabilities:
            if not isinstance(vulnerability, dict):
                raise ValueError("Trivy vulnerability entries must be objects")
            package = vulnerability.get("PkgName")
            if not isinstance(package, str):
                raise ValueError("Trivy vulnerability package name must be a string")
            if package not in TARGET_PACKAGES:
                continue

            version = vulnerability.get("InstalledVersion")
            vulnerability_id = vulnerability.get("VulnerabilityID")
            if not isinstance(version, str) or not isinstance(vulnerability_id, str):
                raise ValueError("target Trivy finding lacks version or vulnerability ID")
            path = vulnerability.get("PkgPath")
            display_path = path if isinstance(path, str) and path else "unknown"
            lines.append(
                "agent dependency finding: "
                f"package={package} version={version} id={vulnerability_id} path={display_path}"
            )
    return lines


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: report_trivy_agent_cves.py TRIVY_JSON", file=sys.stderr)
        return 2
    try:
        report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
        inventory = render_inventory(report)
        lines = render_findings(report)
    except (OSError, ValueError) as error:
        print(f"could not read Trivy dependency paths: {error}", file=sys.stderr)
        return 2
    for line in inventory:
        print(line)
    for line in lines:
        print(line)
    print(f"selected agent dependency inventory entries: {len(inventory)}")
    print(f"selected agent dependency findings: {len(lines)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
