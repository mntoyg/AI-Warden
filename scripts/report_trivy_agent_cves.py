"""Print retained Trivy paths for selected bundled-agent dependencies."""

from __future__ import annotations

import json
import sys
from pathlib import Path


TARGET_PACKAGES = frozenset({"setuptools", "soupsieve", "tar"})


def render_findings(report: object) -> list[str]:
    if not isinstance(report, dict):
        raise ValueError("Trivy report must be an object")
    results = report.get("Results")
    if not isinstance(results, list):
        raise ValueError("Trivy Results must be a list")

    lines: list[str] = []
    for result in results:
        if not isinstance(result, dict):
            raise ValueError("Trivy result entries must be objects")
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
        lines = render_findings(report)
    except (OSError, ValueError) as error:
        print(f"could not read Trivy dependency paths: {error}", file=sys.stderr)
        return 2
    for line in lines:
        print(line)
    print(f"selected agent dependency findings: {len(lines)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
