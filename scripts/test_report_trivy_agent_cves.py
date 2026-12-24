import unittest

from report_trivy_agent_cves import render_findings, render_inventory


class TrivyAgentPathTests(unittest.TestCase):
    def test_reports_paths_for_only_the_selected_agent_packages(self) -> None:
        report = {
            "Results": [
                {
                    "Vulnerabilities": [
                        {
                            "PkgName": "setuptools",
                            "InstalledVersion": "70.3.0",
                            "VulnerabilityID": "CVE-2025-47273",
                            "PkgPath": "opt/agents/venv/lib/python3.11/site-packages/setuptools-70.3.0.dist-info/METADATA",
                        },
                        {
                            "PkgName": "soupsieve",
                            "InstalledVersion": "2.8.4",
                            "VulnerabilityID": "CVE-2026-126190",
                            "PkgPath": "opt/agents/venv/lib/python3.11/site-packages/soupsieve-2.8.4.dist-info/METADATA",
                        },
                        {
                            "PkgName": "tar",
                            "InstalledVersion": "7.5.22",
                            "VulnerabilityID": "CVE-2026-140118",
                            "PkgPath": "usr/local/lib/node_modules/npm/node_modules/tar/package.json",
                        },
                        {
                            "PkgName": "urllib3",
                            "InstalledVersion": "2.8.0",
                            "VulnerabilityID": "CVE-irrelevant",
                            "PkgPath": "opt/agents/venv/lib/python3.11/site-packages/urllib3/METADATA",
                        },
                    ]
                }
            ]
        }

        self.assertEqual(
            render_findings(report),
            [
                "agent dependency finding: package=setuptools version=70.3.0 id=CVE-2025-47273 path=opt/agents/venv/lib/python3.11/site-packages/setuptools-70.3.0.dist-info/METADATA",
                "agent dependency finding: package=soupsieve version=2.8.4 id=CVE-2026-126190 path=opt/agents/venv/lib/python3.11/site-packages/soupsieve-2.8.4.dist-info/METADATA",
                "agent dependency finding: package=tar version=7.5.22 id=CVE-2026-140118 path=usr/local/lib/node_modules/npm/node_modules/tar/package.json",
            ],
        )

    def test_reports_unknown_when_a_target_path_is_missing(self) -> None:
        report = {
            "Results": [
                {
                    "Vulnerabilities": [
                        {
                            "PkgName": "setuptools",
                            "InstalledVersion": "70.3.0",
                            "VulnerabilityID": "CVE-2025-47273",
                        }
                    ]
                }
            ]
        }

        self.assertEqual(
            render_findings(report),
            [
                "agent dependency finding: package=setuptools version=70.3.0 id=CVE-2025-47273 path=unknown"
            ],
        )

    def test_reports_inventory_version_when_finding_has_no_path(self) -> None:
        report = {
            "Results": [
                {
                    "Target": "python-pkg",
                    "Packages": [
                        {
                            "Name": "setuptools",
                            "Version": "70.3.0",
                            "FilePath": "",
                            "InstalledFiles": [
                                "opt/agents/venv/lib/python3.11/site-packages/setuptools-70.3.0.dist-info/METADATA"
                            ],
                        }
                    ],
                    "Vulnerabilities": [
                        {
                            "PkgName": "setuptools",
                            "InstalledVersion": "70.3.0",
                            "VulnerabilityID": "CVE-2025-47273",
                        }
                    ],
                }
            ]
        }

        self.assertEqual(
            render_inventory(report),
            [
                "agent dependency inventory: package=setuptools version=70.3.0 target=python-pkg file=opt/agents/venv/lib/python3.11/site-packages/setuptools-70.3.0.dist-info/METADATA"
            ],
        )
        self.assertEqual(
            render_findings(report),
            [
                "agent dependency finding: package=setuptools version=70.3.0 id=CVE-2025-47273 path=unknown"
            ],
        )

    def test_rejects_malformed_trivy_report(self) -> None:
        with self.assertRaisesRegex(ValueError, "Results must be a list"):
            render_findings({"Results": {}})


if __name__ == "__main__":
    unittest.main()
