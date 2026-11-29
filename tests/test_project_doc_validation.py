from pathlib import Path

from tools.validate_project_docs import validate_brain, validate_project_docs, validate_skill_file

ROOT = Path(__file__).resolve().parents[1]


def test_repository_skills_and_brain_notes_validate() -> None:
    assert validate_project_docs(ROOT) == []


def test_skill_name_must_match_its_folder(tmp_path: Path) -> None:
    skill_directory = tmp_path / "example-skill"
    skill_directory.mkdir()
    skill_file = skill_directory / "SKILL.md"
    skill_file.write_text(
        "---\nname: different-skill\ndescription: A test skill.\n---\n",
        encoding="utf-8",
    )

    errors = validate_skill_file(skill_file)

    assert any("must match folder" in error for error in errors)


def test_brain_validator_reports_broken_wikilinks(tmp_path: Path) -> None:
    brain = tmp_path / "brain"
    resources = brain / "resources"
    resources.mkdir(parents=True)
    (brain / "index.md").write_text(
        "# Index\n\n## Project\n## Research Notes\n## Architecture Decision Records\n"
        "## Agent Skills\n## Stage Reviews\n",
        encoding="utf-8",
    )
    (brain / "log.md").write_text(
        "# Log\n\n## 29 November 2026\n\n- Run recorded.\n",
        encoding="utf-8",
    )
    (resources / "Example.md").write_text(
        "# Example\n\n## Overview\n## Important Concepts\n## How It Works\n"
        "## Relevance to This Project\n## Related SRS Requirements\n"
        "## Related Notes\n[[Missing-Note]]\n## Sources\n",
        encoding="utf-8",
    )
    for directory in ("inbox", "projects", "areas", "archive"):
        (brain / directory).mkdir()

    errors = validate_brain(tmp_path)

    assert any("unresolved wikilink [[Missing-Note]]" in error for error in errors)
