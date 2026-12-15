from pathlib import Path
import zipfile
import hashlib
import json

ROOT = Path(__file__).resolve().parent

OUTPUT = ROOT / "FetalMetrics_Source.zip"

ALLOWED_EXTENSIONS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".css",
    ".scss",
    ".json",
    ".toml",
    ".ini",
    ".yaml",
    ".yml",
    ".md",
    ".txt",
    ".html",
    ".sql",
}

EXCLUDED_DIRECTORIES = {
    ".venv",
    "venv",
    "node_modules",
    ".next",
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "site-packages",
    "coverage",
    "dist",
    "build",
    "data",
    "outputs",
    "backups",
    "logs",
    "uploads",
    "storage",
    "checkpoints",
    "weights",
    "archive",
    "archives",
    "study_storage",
    "examination_storage",
    "profile_photos",
}

EXCLUDED_NAMES = {
    "secrets.json",
    "credentials.json",
    "service-account.json",
    ".npmrc",
    "export_source.py",
}

SOURCE_DIRECTORIES = [
    "backend",
    "frontend",
    "scripts",
    "research",
]

ROOT_FILES = [
    "requirements.txt",
    "requirements-lock.txt",
    "pyproject.toml",
    "alembic.ini",
    "alembic.enterprise.ini",
    "README.md",
    ".gitignore",
]

MAX_FILE_BYTES = 2 * 1024 * 1024


def eligible(path):

    if not path.is_file() or path.is_symlink():
        return False

    relative = path.relative_to(ROOT)

    parts = {
        item.lower()
        for item in relative.parts
    }

    if parts & EXCLUDED_DIRECTORIES:
        return False

    if path.name.lower() in EXCLUDED_NAMES:
        return False

    if path.name.lower().startswith(".env"):
        return False

    if any(
        word in path.name.lower()
        for word in (
            "secret",
            "credential",
            "private_key",
            "patient_export",
            "password",
        )
    ):
        return False

    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        return False

    if path.stat().st_size > MAX_FILE_BYTES:
        return False

    return True


def collect_files():

    files = set()

    for directory_name in SOURCE_DIRECTORIES:

        directory = ROOT / directory_name

        if not directory.exists():
            continue

        for path in directory.rglob("*"):

            if eligible(path):
                files.add(path)

    for filename in ROOT_FILES:

        path = ROOT / filename

        if eligible(path):
            files.add(path)

    return sorted(files)


def main():

    files = collect_files()

    manifest = []

    with zipfile.ZipFile(
        OUTPUT,
        "w",
        compression=zipfile.ZIP_DEFLATED,
    ) as archive:

        for path in files:

            relative = path.relative_to(ROOT)

            content = path.read_bytes()

            archive.writestr(
                relative.as_posix(),
                content,
            )

            manifest.append({
                "path": relative.as_posix(),
                "bytes": len(content),
                "sha256": hashlib.sha256(
                    content
                ).hexdigest(),
            })

        archive.writestr(
            "SOURCE_MANIFEST.json",
            json.dumps(
                manifest,
                indent=2,
            ),
        )

    print("=" * 60)
    print("FETALMETRICS SOURCE EXPORT")
    print("=" * 60)
    print("Files:", len(files))
    print("Output:", OUTPUT)
    print(
        "Size:",
        round(
            OUTPUT.stat().st_size / 1024 / 1024,
            2,
        ),
        "MB",
    )
    print("=" * 60)

    print(
        "Inspect the ZIP for passwords, "
        "API keys and private information "
        "before sharing."
    )


if __name__ == "__main__":
    main()
