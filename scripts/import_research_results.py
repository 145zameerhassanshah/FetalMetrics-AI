
import argparse
import csv
import hashlib
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.research.database import (
    database,
    initialize_database,
)


REQUIRED_COLUMNS = {
    "filename",
    "reference_hc_mm",
    "predicted_hc_mm",
    "absolute_error_mm",
    "dice",
    "status",
}


def sha256(path):
    digest = hashlib.sha256()

    with open(path, "rb") as file:
        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest()


def parse_number(value, field, filename):
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"{filename}: invalid {field}"
        ) from exc

    if not math.isfinite(number):
        raise ValueError(
            f"{filename}: non-finite {field}"
        )

    return number


def load_csv(path):
    with path.open(
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError("CSV has no header")

        missing = REQUIRED_COLUMNS - set(
            reader.fieldnames
        )

        if missing:
            raise ValueError(
                f"Missing columns: {sorted(missing)}"
            )

        rows = list(reader)

    if not rows:
        raise ValueError("CSV contains no predictions")

    cleaned = []
    seen = set()

    for row in rows:
        filename = row["filename"].strip()
        status = row["status"].strip()

        if not filename:
            raise ValueError("Empty filename")

        if filename in seen:
            raise ValueError(
                f"Duplicate filename: {filename}"
            )

        if status != "ok":
            raise ValueError(
                f"{filename}: unsupported status {status!r}. "
                "This importer currently requires successful "
                "predictions for each case."
            )

        seen.add(filename)

        reference = parse_number(
            row["reference_hc_mm"],
            "reference_hc_mm",
            filename
        )

        predicted = parse_number(
            row["predicted_hc_mm"],
            "predicted_hc_mm",
            filename
        )

        error = parse_number(
            row["absolute_error_mm"],
            "absolute_error_mm",
            filename
        )

        dice = parse_number(
            row["dice"],
            "dice",
            filename
        )

        if reference <= 0 or predicted <= 0:
            raise ValueError(
                f"{filename}: HC must be positive"
            )

        if not 0 <= dice <= 1:
            raise ValueError(
                f"{filename}: Dice outside [0,1]"
            )

        if not math.isclose(
            error,
            abs(predicted - reference),
            abs_tol=0.005
        ):
            raise ValueError(
                f"{filename}: HC error mismatch"
            )

        cleaned.append((
            filename,
            reference,
            predicted,
            error,
            dice,
            status
        ))

    return cleaned


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--code",
        required=True
    )

    parser.add_argument(
        "--model-name",
        required=True
    )

    parser.add_argument(
        "--epochs",
        required=True,
        type=int
    )

    parser.add_argument(
        "--csv",
        required=True,
        type=Path
    )

    parser.add_argument(
        "--checkpoint",
        type=Path
    )

    parser.add_argument(
        "--split",
        default="validation",
        choices=["validation"]
    )

    args = parser.parse_args()

    code = args.code.strip()

    if not code or len(code) > 32:
        raise ValueError("Invalid experiment code")

    if args.epochs <= 0:
        raise ValueError("Epochs must be positive")

    path = args.csv.resolve()

    if not path.is_file():
        raise FileNotFoundError(path)

    # This is development-only import tooling.
    # The independent holdout is not accepted.
    if "holdout" in str(path).lower():
        raise ValueError(
            "Holdout import is blocked during development."
        )

    checkpoint_path = None
    checkpoint_hash = None

    if args.checkpoint:
        checkpoint = args.checkpoint.resolve()

        if not checkpoint.is_file():
            raise FileNotFoundError(checkpoint)

        checkpoint_path = str(checkpoint)
        checkpoint_hash = sha256(checkpoint)

    rows = load_csv(path)
    source_hash = sha256(path)

    print(f"Experiment: {code}")
    print(f"Rows: {len(rows)}")
    print(f"Source SHA256: {source_hash}")

    initialize_database()

    with database() as con:
        con.execute("""
            INSERT INTO experiments (
                code,
                model_name,
                dataset_name,
                dataset_split,
                epochs,
                checkpoint_path,
                checkpoint_sha256,
                source_csv,
                source_sha256
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(code) DO UPDATE SET
                model_name = excluded.model_name,
                dataset_name = excluded.dataset_name,
                dataset_split = excluded.dataset_split,
                epochs = excluded.epochs,
                checkpoint_path = excluded.checkpoint_path,
                checkpoint_sha256 = excluded.checkpoint_sha256,
                source_csv = excluded.source_csv,
                source_sha256 = excluded.source_sha256,
                imported_at = CURRENT_TIMESTAMP
        """, (
            code,
            args.model_name,
            "HC18",
            args.split,
            args.epochs,
            checkpoint_path,
            checkpoint_hash,
            str(path),
            source_hash
        ))

        experiment_id = con.execute("""
            SELECT id
            FROM experiments
            WHERE code = ?
        """, (code,)).fetchone()["id"]

        con.execute("""
            DELETE FROM predictions
            WHERE experiment_id = ?
        """, (experiment_id,))

        con.executemany("""
            INSERT INTO predictions (
                experiment_id,
                filename,
                reference_hc_mm,
                predicted_hc_mm,
                absolute_error_mm,
                dice,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [
            (experiment_id, *row)
            for row in rows
        ])

    print(
        f"SUCCESS: {code} imported into SQLite."
    )


if __name__ == "__main__":
    main()
