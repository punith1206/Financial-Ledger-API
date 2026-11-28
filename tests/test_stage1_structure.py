
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_required_directories_exist():
    directories = [
        ".github/workflows",
        "brain/inbox",
        "brain/projects",
        "brain/areas",
        "brain/resources",
        "brain/archive",
        "docs/adr",
        "skills/brain-ingest",
        "app",
        "tests",
    ]

    for directory in directories:
        assert (ROOT / directory).is_dir(), f"Missing directory: {directory}"


def test_required_files_exist():
    files = [
        "AGENTS.md",
        "README.md",
        ".gitignore",
        "requirements-dev.txt",
        "pyproject.toml",
        "brain/index.md",
        "brain/log.md",
        "docs/adr/ADR-001-technology-stack.md",
        "skills/brain-ingest/SKILL.md",
        ".github/workflows/ci.yml",
    ]

    for file in files:
        assert (ROOT / file).is_file(), f"Missing file: {file}"
