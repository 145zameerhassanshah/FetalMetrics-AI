
from pathlib import Path
import ast
import json
import hashlib

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]

MANIFEST = ROOT / (
    "outputs/dataset_splits/final_training_manifest.csv"
)

PREDICTIONS = ROOT / (
    "outputs/unet_evaluation/validation_predictions.csv"
)

HISTORY = ROOT / (
    "outputs/unet_baseline/training_history.csv"
)

CHECKPOINT = ROOT / (
    "outputs/unet_baseline/best_unet.pt"
)

OUTPUT = ROOT / "outputs/project_audit"
OUTPUT.mkdir(parents=True, exist_ok=True)

checks = []


def record(name, status, details):
    checks.append({
        "check": name,
        "status": status,
        "details": str(details)
    })

    print(f"[{status}] {name}: {details}")


def file_hash(path):
    sha = hashlib.sha256()

    with open(path, "rb") as f:
        for chunk in iter(
            lambda: f.read(1024 * 1024),
            b""
        ):
            sha.update(chunk)

    return sha.hexdigest()


def resolve_path(value):
    path = Path(str(value))

    if path.is_absolute():
        return path

    return ROOT / path


print("\n===== FETALMETRICS PROJECT AUDIT =====")

# =====================================
# 1. EXISTING SOURCE CODE AUDIT
# =====================================

scripts_dir = ROOT / "scripts"
scripts = sorted(scripts_dir.glob("*.py"))

syntax_errors = []

for script in scripts:
    try:
        source = script.read_text(
            encoding="utf-8-sig"
        )
        ast.parse(source, filename=str(script))

    except (SyntaxError, UnicodeError) as e:
        syntax_errors.append(
            f"{script.name}: {e}"
        )

record(
    "Python script syntax",
    "PASS" if not syntax_errors else "FAIL",
    f"{len(scripts)} scripts checked; "
    f"errors={syntax_errors}"
)

# =====================================
# 2. DATASET MANIFEST
# =====================================

if not MANIFEST.exists():
    record(
        "Manifest exists",
        "FAIL",
        str(MANIFEST)
    )
    raise SystemExit(1)

df = pd.read_csv(
    MANIFEST,
    dtype={"subject_group": str}
)

record(
    "Total manifest records",
    "PASS" if len(df) == 999 else "FAIL",
    len(df)
)

expected = {
    "train": 588,
    "validation": 79,
    "calibration": 70,
    "holdout": 262
}

counts = df["final_split"].value_counts()

for split, expected_count in expected.items():
    actual = int(counts.get(split, 0))

    record(
        f"{split} record count",
        "PASS" if actual == expected_count else "FAIL",
        f"{actual} / expected {expected_count}"
    )

record(
    "Duplicate filenames",
    "PASS" if df.filename.is_unique else "FAIL",
    int(df.filename.duplicated().sum())
)

# =====================================
# 3. CHECK SPLIT LEAKAGE
# =====================================

splits = list(expected)

for i, a in enumerate(splits):
    for b in splits[i + 1:]:

        x = df[df.final_split == a]
        y = df[df.final_split == b]

        groups_x = set(x.subject_group.dropna())
        groups_y = set(y.subject_group.dropna())

        overlap = groups_x & groups_y

        record(
            f"Subject-group overlap {a}/{b}",
            "PASS" if not overlap else "FAIL",
            len(overlap)
        )

        if "image_sha256" in df.columns:
            hashes_x = set(
                x.image_sha256.dropna()
            )

            hashes_y = set(
                y.image_sha256.dropna()
            )

            hash_overlap = hashes_x & hashes_y

            record(
                f"Image-hash overlap {a}/{b}",
                "PASS" if not hash_overlap else "FAIL",
                len(hash_overlap)
            )

# =====================================
# 4. DUPLICATE IMAGE CHECK
# =====================================

if "image_sha256" in df.columns:

    duplicates = df[
        df.duplicated(
            "image_sha256",
            keep=False
        )
    ].copy()

    duplicates.to_csv(
        OUTPUT / "duplicate_records.csv",
        index=False
    )

    record(
        "Exact duplicate image records",
        "WARN" if len(duplicates) else "PASS",
        len(duplicates)
    )

# =====================================
# 5. TRAINING DEDUPLICATION
# =====================================

train = df[df.final_split == "train"]

flag = (
    train["use_for_training"]
    .astype(str)
    .str.lower()
    == "true"
)

actual_training = int(flag.sum())

record(
    "Unique training cases",
    "PASS" if actual_training == 587 else "FAIL",
    actual_training
)

# =====================================
# 6. MISSING FILE CHECK
# =====================================

for column in ["image_path", "annotation_path"]:

    if column not in df.columns:
        record(
            f"{column} available",
            "FAIL",
            "Missing column"
        )
        continue

    missing = []

    for value in df[column]:
        if not resolve_path(value).is_file():
            missing.append(str(value))

    record(
        f"Missing {column}",
        "PASS" if not missing else "FAIL",
        len(missing)
    )

    if missing:
        (
            OUTPUT / f"missing_{column}.txt"
        ).write_text(
            "\n".join(missing),
            encoding="utf-8"
        )

# =====================================
# 7. METADATA VALIDATION
# =====================================

for column in [
    "pixel size(mm)",
    "head circumference (mm)"
]:

    if column not in df.columns:
        record(
            f"{column} metadata",
            "FAIL",
            "Column missing"
        )
        continue

    values = pd.to_numeric(
        df[column],
        errors="coerce"
    )

    invalid = (
        values.isna()
        | ~np.isfinite(values)
        | (values <= 0)
    )

    record(
        f"{column} numeric integrity",
        "PASS" if not invalid.any() else "FAIL",
        f"Invalid values: {int(invalid.sum())}"
    )

# =====================================
# 8. CHECKPOINT VERIFICATION
# =====================================

if CHECKPOINT.exists():

    checkpoint = torch.load(
        CHECKPOINT,
        map_location="cpu",
        weights_only=True
    )

    record(
        "Model checkpoint",
        "PASS",
        f"epoch={checkpoint.get('epoch')}, "
        f"dice={checkpoint.get('validation_dice')}"
    )

    record(
        "Model weights available",
        "PASS" if "model_state_dict" in checkpoint
        else "FAIL",
        "model_state_dict"
    )

else:
    record(
        "Model checkpoint",
        "FAIL",
        str(CHECKPOINT)
    )

# =====================================
# 9. TRAINING HISTORY
# =====================================

if HISTORY.exists():

    history = pd.read_csv(HISTORY)

    best_row = history.loc[
        history.val_dice.idxmax()
    ]

    record(
        "Training history",
        "PASS",
        f"epochs={len(history)}, "
        f"best_epoch={int(best_row.epoch)}, "
        f"best_dice={best_row.val_dice:.4f}"
    )

else:
    record(
        "Training history",
        "FAIL",
        str(HISTORY)
    )

# =====================================
# 10. VALIDATION PREDICTIONS
# =====================================

if PREDICTIONS.exists():

    predictions = pd.read_csv(PREDICTIONS)

    record(
        "Validation predictions",
        "PASS" if len(predictions) == 79
        else "FAIL",
        len(predictions)
    )

    validation_names = set(
        df.loc[
            df.final_split == "validation",
            "filename"
        ]
    )

    prediction_names = set(
        predictions.filename
    )

    same_cases = (
        validation_names == prediction_names
        and predictions.filename.is_unique
    )

    record(
        "Evaluation uses validation only",
        "PASS" if same_cases else "FAIL",
        f"Same cases: {same_cases}"
    )

    successful = predictions[
        predictions.status == "ok"
    ].copy()

    recalculated_errors = (
        successful.predicted_hc_mm
        - successful.reference_hc_mm
    ).abs()

    stored_errors = (
        successful.absolute_error_mm
    )

    error_mismatch = int(
        (~np.isclose(
            recalculated_errors,
            stored_errors,
            rtol=1e-5,
            atol=1e-4
        )).sum()
    )

    record(
        "HC error arithmetic",
        "PASS" if error_mismatch == 0 else "FAIL",
        f"Mismatched rows: {error_mismatch}"
    )

    metrics = {
        "total_cases": len(predictions),
        "successful_predictions": len(successful),
        "failed_predictions": (
            len(predictions) - len(successful)
        ),
        "mean_dice": float(
            predictions.dice.mean()
        ),
        "hc_mae_mm": float(
            recalculated_errors.mean()
        ),
        "hc_median_ae_mm": float(
            recalculated_errors.median()
        ),
        "hc_p95_ae_mm": float(
            np.percentile(recalculated_errors, 95)
        ),
        "hc_max_error_mm": float(
            recalculated_errors.max()
        )
    }

    with open(
        OUTPUT / "baseline_metrics.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(metrics, f, indent=2)

    print("\n===== VERIFIED B0 METRICS =====")
    print(json.dumps(metrics, indent=2))

else:
    record(
        "Validation predictions",
        "FAIL",
        str(PREDICTIONS)
    )

# =====================================
# 11. FINAL AUDIT REPORT
# =====================================

report = pd.DataFrame(checks)

report.to_csv(
    OUTPUT / "audit_checks.csv",
    index=False
)

print("\n===== FINAL AUDIT SUMMARY =====")

print(
    report.status.value_counts().to_string()
)

print("\nReports:", OUTPUT)
print("AUDIT FINISHED")
