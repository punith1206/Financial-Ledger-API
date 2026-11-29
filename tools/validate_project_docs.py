"""Validate agent-skill frontmatter and the repository's Second Brain conventions."""

from __future__ import annotations

import re
import sys
from collections.abc import Iterable
from pathlib import Path

import yaml

_SKILL_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_WIKILINK = re.compile(r"\[\[([^\]]+)\]\]")
_RESEARCH_SECTIONS = {
    "overview",
    "important concepts",
    "how it works",
    "related srs requirements",
    "related notes",
    "sources",
}
_RESEARCH_SECTION_ALIASES = {
    "important concepts": {
        "general http semantics (rfc 9110, section 9.2.2)",
        "why retries can cause duplicate operations",
        "idempotency key (project behaviour, srs)",
        "request fingerprint (project behaviour, srs)",
    },
    "how it works": {"how the wallet api handles each case"},
}
_INDEX_SECTIONS = {
    "project",
    "research notes",
    "architecture decision records",
    "agent skills",
    "stage reviews",
}


def validate_skill_file(path: Path) -> list[str]:
    errors: list[str] = []
    display_path = path.as_posix()
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next((index for index, line in enumerate(lines) if line.strip()), None)

    if start is None or lines[start].strip() != "---":
        return [f"{display_path}: missing YAML frontmatter"]

    try:
        end = lines.index("---", start + 1)
    except ValueError:
        return [f"{display_path}: unterminated YAML frontmatter"]

    try:
        metadata = yaml.safe_load("\n".join(lines[start + 1 : end]))
    except yaml.YAMLError as exc:
        return [f"{display_path}: invalid YAML frontmatter ({exc})"]

    if not isinstance(metadata, dict):
        return [f"{display_path}: frontmatter must be a YAML mapping"]

    name = metadata.get("name")
    if not isinstance(name, str) or not _SKILL_NAME.fullmatch(name):
        errors.append(f"{display_path}: name must be lowercase kebab-case")
    elif name != path.parent.name:
        errors.append(
            f"{display_path}: name {name!r} must match folder {path.parent.name!r}"
        )

    description = metadata.get("description")
    if not isinstance(description, str) or not description.strip():
        errors.append(f"{display_path}: description must be a non-empty string")

    return errors


def _normalized_heading(heading: str) -> str:
    return re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", heading).strip().casefold()


def _validate_wikilinks(
    note_paths: Iterable[Path],
    linkable_paths: Iterable[Path],
    root: Path,
) -> list[str]:
    linkable_names = {path.stem.casefold() for path in linkable_paths}
    errors: list[str] = []

    for path in note_paths:
        text = path.read_text(encoding="utf-8")
        for line_number, line in enumerate(text.splitlines(), start=1):
            for match in _WIKILINK.finditer(line):
                target = match.group(1).split("|", 1)[0].split("#", 1)[0].strip()
                if not target:
                    continue
                target_name = Path(target).stem.casefold()
                if target_name not in linkable_names:
                    relative_path = path.relative_to(root).as_posix()
                    errors.append(
                        f"{relative_path}:{line_number}: unresolved wikilink [[{target}]]"
                    )

    return errors


def validate_brain(root: Path) -> list[str]:
    brain_root = root / "brain"
    errors: list[str] = []
    required_paths = (
        brain_root / "index.md",
        brain_root / "log.md",
    )
    required_directories = (
        brain_root / "inbox",
        brain_root / "projects",
        brain_root / "areas",
        brain_root / "resources",
        brain_root / "archive",
    )

    for path in required_paths:
        if not path.is_file():
            errors.append(f"{path.relative_to(root).as_posix()}: required Brain file is missing")
    for path in required_directories:
        if not path.is_dir():
            errors.append(
                f"{path.relative_to(root).as_posix()}: required PARA directory is missing"
            )

    note_paths = sorted(brain_root.rglob("*.md")) if brain_root.is_dir() else []
    if not note_paths:
        return errors + ["brain/: no Markdown notes found"]

    for path in note_paths:
        relative_path = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        headings = [
            match.group(1).strip()
            for line in text.splitlines()
            if (match := re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line))
        ]
        if not headings or not headings[0]:
            errors.append(f"{relative_path}: missing a Markdown title")

        normalized_headings = {_normalized_heading(heading) for heading in headings}
        if path == brain_root / "index.md":
            missing = _INDEX_SECTIONS - normalized_headings
            for section in sorted(missing):
                errors.append(f"{relative_path}: missing required section {section!r}")
        elif path == brain_root / "log.md":
            has_date_heading = any(
                re.fullmatch(r"\d{1,2} [A-Za-z]+ \d{4}", heading)
                for heading in headings
            )
            if not has_date_heading:
                errors.append(f"{relative_path}: missing a dated activity-log section")
        elif path.parent == brain_root / "resources":
            missing = _RESEARCH_SECTIONS - normalized_headings
            for section, aliases in _RESEARCH_SECTION_ALIASES.items():
                if section in missing and normalized_headings.intersection(aliases):
                    missing.remove(section)
            if not any(
                heading.casefold().startswith("relevance to ")
                for heading in headings
            ) and "how the wallet api handles each case" not in normalized_headings:
                missing.add("relevance to this project")
            for section in sorted(missing):
                errors.append(f"{relative_path}: missing required research section {section!r}")
        elif re.fullmatch(r"Stage-.+-Review\.md", path.name):
            for section in ("what worked", "what did not work", "what to change"):
                if section not in normalized_headings:
                    errors.append(f"{relative_path}: missing required review section {section!r}")

    linkable_paths = (
        list(root.glob("*.md"))
        + list((root / "brain").rglob("*.md"))
        + list((root / "docs").rglob("*.md"))
        + list((root / "skills").rglob("*.md"))
    )
    errors.extend(_validate_wikilinks(note_paths, linkable_paths, root))
    return errors


def validate_project_docs(root: Path) -> list[str]:
    errors: list[str] = []
    skills_root = root / "skills"
    if not skills_root.is_dir():
        errors.append("skills/: required directory is missing")
    else:
        skill_files = sorted(skills_root.rglob("SKILL.md"))
        if not skill_files:
            errors.append("skills/: no SKILL.md files found")
        for path in skill_files:
            errors.extend(validate_skill_file(path))
        for directory in sorted(path for path in skills_root.iterdir() if path.is_dir()):
            if not (directory / "SKILL.md").is_file():
                errors.append(
                    f"{directory.relative_to(root).as_posix()}: missing SKILL.md"
                )

    errors.extend(validate_brain(root))
    return errors


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    errors = validate_project_docs(root)
    if errors:
        print("Project documentation validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    skill_count = len(list((root / "skills").rglob("SKILL.md")))
    note_count = len(list((root / "brain").rglob("*.md")))
    print(f"Validated {skill_count} skills and {note_count} Brain notes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
