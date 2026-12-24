import unittest

from patch_aider_metadata import patch_metadata, patch_model_info_lookup


class PatchAiderMetadataTests(unittest.TestCase):
    def test_local_metadata_skips_litellm_lookup_without_changing_remote_models(self) -> None:
        source = """        litellm_info = None
        if litellm._lazy_module or not cached_info:
            try:
                litellm_info = litellm.get_model_info(model)
            except Exception as ex:
                print(str(ex))
"""

        patched = patch_model_info_lookup(source)

        self.assertIn(
            "has_local_model_info = model in self.local_model_metadata and bool(cached_info)",
            patched,
        )
        self.assertIn(
            "if not has_local_model_info and (litellm._lazy_module or not cached_info):",
            patched,
        )
        self.assertIn("litellm_info = litellm.get_model_info(model)", patched)
        self.assertNotIn("if litellm._lazy_module or not cached_info:", patched)

    def test_rejects_unexpected_model_info_lookup(self) -> None:
        with self.assertRaisesRegex(ValueError, "expected one known Aider model-info lookup"):
            patch_model_info_lookup("litellm_info = None\n")

    def test_updates_only_expected_vulnerable_exact_pins(self) -> None:
        source = """Metadata-Version: 2.1
Name: aider-chat
Version: 0.86.2
Requires-Dist: anyio==4.12.1
Requires-Dist: certifi==2026.1.4
Requires-Dist: fastapi==0.128.8
Requires-Dist: aiohttp==3.13.3
Requires-Dist: fsspec==2026.2.0
Requires-Dist: GitPython==3.1.46
Requires-Dist: importlib-metadata==7.2.1
Requires-Dist: litellm==1.81.10
Requires-Dist: pillow==12.1.1
Requires-Dist: pillow==12.1.1; extra == "dev"
Requires-Dist: soupsieve==2.8.3
Requires-Dist: starlette==0.52.1
Requires-Dist: urllib3==2.6.3
Requires-Dist: yarl==1.22.0
Requires-Dist: requests>=2.31

Package description.
"""

        patched = patch_metadata(source)

        self.assertIn("Requires-Dist: anyio==4.14.2", patched)
        self.assertIn("Requires-Dist: aiohttp==3.14.4", patched)
        self.assertIn("Requires-Dist: certifi==2026.10.18", patched)
        self.assertIn("Requires-Dist: fastapi==0.136.3", patched)
        self.assertIn("Requires-Dist: fsspec==2026.6.0", patched)
        self.assertIn("Requires-Dist: GitPython==3.2.1", patched)
        self.assertIn("Requires-Dist: importlib-metadata==8.0.0", patched)
        self.assertIn("Requires-Dist: litellm==1.101.3", patched)
        self.assertIn("Requires-Dist: pillow==13.0.0", patched)
        self.assertIn('Requires-Dist: pillow==13.0.0; extra == "dev"', patched)
        self.assertIn("Requires-Dist: soupsieve==4.0.0", patched)
        self.assertIn("Requires-Dist: starlette==1.3.1", patched)
        self.assertIn("Requires-Dist: urllib3==2.8.0", patched)
        self.assertIn("Requires-Dist: yarl==1.25.1", patched)
        self.assertIn("Requires-Dist: requests>=2.31", patched)
        self.assertIn("Package description.", patched)

    def test_rejects_unexpected_aider_version(self) -> None:
        source = "Name: aider-chat\nVersion: 0.87.0\n"

        with self.assertRaisesRegex(ValueError, "expected aider-chat 0.86.2"):
            patch_metadata(source)

    def test_rejects_unexpected_dependency_pin(self) -> None:
        source = """Name: aider-chat
Version: 0.86.2
Requires-Dist: anyio==4.12.2
Requires-Dist: GitPython==3.1.46
Requires-Dist: litellm==1.81.10
Requires-Dist: pillow==12.1.1
"""

        with self.assertRaisesRegex(ValueError, "unexpected anyio requirement"):
            patch_metadata(source)

    def test_preserves_crlf_metadata_and_body(self) -> None:
        source = (
            "Name: aider-chat\r\n"
            "Version: 0.86.2\r\n"
            "Requires-Dist: anyio==4.12.1\r\n"
            "Requires-Dist: certifi==2026.1.4\r\n"
            "Requires-Dist: fastapi==0.128.8\r\n"
            "Requires-Dist: aiohttp==3.13.3\r\n"
            "Requires-Dist: fsspec==2026.2.0\r\n"
            "Requires-Dist: GitPython==3.1.46\r\n"
            "Requires-Dist: importlib-metadata==7.2.1\r\n"
            "Requires-Dist: litellm==1.81.10\r\n"
            "Requires-Dist: pillow==12.1.1\r\n"
            "Requires-Dist: soupsieve==2.8.3\r\n"
            "Requires-Dist: starlette==0.52.1\r\n"
            "Requires-Dist: urllib3==2.6.3\r\n"
            "Requires-Dist: yarl==1.22.0\r\n"
            "\r\n"
            "Package description.\r\n"
        )

        patched = patch_metadata(source)

        self.assertIn("Requires-Dist: anyio==4.14.2\r\n", patched)
        self.assertIn("Requires-Dist: certifi==2026.10.18\r\n", patched)
        self.assertIn("Requires-Dist: fastapi==0.136.3\r\n", patched)
        self.assertIn("Requires-Dist: aiohttp==3.14.4\r\n", patched)
        self.assertIn("Requires-Dist: starlette==1.3.1\r\n", patched)
        self.assertIn("Requires-Dist: importlib-metadata==8.0.0\r\n", patched)
        self.assertIn("\r\n\r\nPackage description.\r\n", patched)
        self.assertNotIn("\n\nPackage description.", patched)

    def test_rejects_missing_or_duplicate_target_dependencies(self) -> None:
        with self.assertRaisesRegex(ValueError, "expected at least one aiohttp requirement"):
            patch_metadata("Name: aider-chat\nVersion: 0.86.2\n")

        duplicate = """Name: aider-chat
Version: 0.86.2
Requires-Dist: anyio==4.12.1
Requires-Dist: anyio==4.12.1
Requires-Dist: certifi==2026.1.4
Requires-Dist: GitPython==3.1.46
Requires-Dist: importlib-metadata==7.2.1
Requires-Dist: litellm==1.81.10
Requires-Dist: pillow==12.1.1
"""
        with self.assertRaisesRegex(ValueError, "duplicate anyio requirement"):
            patch_metadata(duplicate)


if __name__ == "__main__":
    unittest.main()
