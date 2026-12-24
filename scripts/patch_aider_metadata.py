"""Apply AI Warden's reviewed dependency compatibility patch to Aider metadata."""

from __future__ import annotations

import importlib.metadata
import sys
from pathlib import Path


EXPECTED_VERSION = "0.86.2"
DEPENDENCY_PATCHES = {
    "anyio": ("anyio==4.12.1", "anyio>=4.14.2,<5"),
    "gitpython": ("GitPython==3.1.46", "GitPython>=3.1.59,<4"),
    "litellm": ("litellm==1.81.10", "litellm>=1.83.0,<2"),
    "pillow": ("pillow==12.1.1", "pillow>=13.0.0,<14"),
}


def canonicalize_name(name: str) -> str:
    return "-".join(part for part in name.lower().replace("_", "-").replace(".", "-").split("-") if part)


def requirement_name(requirement: str) -> str:
    name_end = len(requirement)
    for separator in "<=>!~[; ":
        position = requirement.find(separator)
        if position >= 0:
            name_end = min(name_end, position)
    name = requirement[:name_end].strip()
    if not name or not all(character.isalnum() or character in "-_." for character in name):
        raise ValueError(f"invalid Requires-Dist value: {requirement!r}")
    return canonicalize_name(name)


def patch_metadata(metadata: str) -> str:
    if "\r\n\r\n" in metadata:
        separator = "\r\n\r\n"
        line_separator = "\r\n"
    elif "\n\n" in metadata:
        separator = "\n\n"
        line_separator = "\n"
    else:
        separator = ""
        line_separator = "\n"
    if separator:
        header_lines, _, body = metadata.partition(separator)
    else:
        header_lines = metadata.rstrip("\r\n")
        body = ""

    headers = header_lines.splitlines()
    names = [line.partition(":")[2].strip() for line in headers if line.lower().startswith("name:")]
    versions = [line.partition(":")[2].strip() for line in headers if line.lower().startswith("version:")]
    if len(names) != 1 or canonicalize_name(names[0]) != "aider-chat":
        raise ValueError("expected exactly one aider-chat Name field")
    if len(versions) != 1 or versions[0] != EXPECTED_VERSION:
        raise ValueError(f"expected aider-chat {EXPECTED_VERSION} metadata")

    expected_by_name = {name: values for name, values in DEPENDENCY_PATCHES.items()}
    counts = {name: 0 for name in expected_by_name}
    patched_headers: list[str] = []
    for line in headers:
        field, field_separator, value = line.partition(":")
        if not field_separator or field.lower() != "requires-dist":
            patched_headers.append(line)
            continue

        dependency_name = requirement_name(value.strip())
        patch = expected_by_name.get(dependency_name)
        if patch is None:
            patched_headers.append(line)
            continue

        counts[dependency_name] += 1
        expected, replacement = patch
        actual = value.strip()
        actual_name = requirement_name(actual)
        expected_name = requirement_name(expected)
        if actual_name != expected_name or actual.lower() != expected.lower():
            raise ValueError(f"unexpected {dependency_name} requirement: {actual}")
        patched_headers.append(f"{field}: {replacement}")

    for name, count in counts.items():
        if count != 1:
            raise ValueError(f"expected exactly one {name} requirement, found {count}")

    return line_separator.join(patched_headers) + (separator + body if separator else line_separator)


def find_metadata_path() -> Path:
    distribution = importlib.metadata.distribution("aider-chat")
    if distribution.version != EXPECTED_VERSION:
        raise ValueError(f"expected aider-chat {EXPECTED_VERSION}, found {distribution.version}")
    files = distribution.files
    if files is None:
        raise ValueError("Aider distribution does not list installed files")
    matches = [
        distribution.locate_file(file)
        for file in files
        if file.name == "METADATA" and any(part.endswith(".dist-info") for part in file.parts)
    ]
    if len(matches) != 1:
        raise ValueError(f"expected one Aider dist-info METADATA file, found {len(matches)}")
    return Path(matches[0])


def main() -> int:
    try:
        metadata_path = find_metadata_path()
        original = metadata_path.read_text(encoding="utf-8")
        patched = patch_metadata(original)
        metadata_path.write_text(patched, encoding="utf-8", newline="")
    except (OSError, ValueError) as error:
        print(f"Aider packaging patch failed: {error}", file=sys.stderr)
        return 1
    print(f"Patched Aider dependency metadata at {metadata_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
