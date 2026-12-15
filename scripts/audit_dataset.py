
from pathlib import Path
from collections import Counter
import hashlib

import cv2
import numpy as np
import pandas as pd


# ============================================
# 1. CONFIGURATION
# ============================================

BASE = Path("data/raw")
TRAIN_DIR = BASE / "training_set"
TEST_DIR = BASE / "test_set"

TRAIN_CSV = BASE / "training_set_pixel_size_and_HC.csv"
TEST_CSV = BASE / "test_set_pixel_size.csv"

OUTPUT_DIR = Path("outputs/data_audit")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

REQUIRED_TRAIN = [
    "filename",
    "pixel size(mm)",
    "head circumference (mm)"
]

REQUIRED_TEST = [
    "filename",
    "pixel size(mm)"
]


# ============================================
# 2. HELPERS
# ============================================

def image_hash(path):
    """SHA256 hash of the original file."""
    sha = hashlib.sha256()

    with open(path, "rb") as f:
        for block in iter(
            lambda: f.read(1024 * 1024), b""
        ):
            sha.update(block)

    return sha.hexdigest()


def build_lookup(directory, annotations=False):
    """Locate PNG images inside nested directories."""
    lookup = {}

    for path in directory.rglob("*.png"):
        is_annotation = path.stem.endswith(
            "_Annotation"
        )

        if is_annotation != annotations:
            continue

        if path.name in lookup:
            raise ValueError(
                f"Duplicate filename found: {path.name}"
            )

        lookup[path.name] = path

    return lookup


def load_grayscale(path):
    image = cv2.imread(
        str(path),
        cv2.IMREAD_GRAYSCALE
    )

    if image is None:
        raise ValueError(
            f"Cannot read image: {path}"
        )

    return image


def quality_metrics(image):
    """Descriptive image statistics, not clinical quality."""
    laplacian = cv2.Laplacian(
        image,
        cv2.CV_64F
    )

    return {
        "brightness_mean": float(image.mean()),
        "contrast_std": float(image.std()),
        "laplacian_variance": float(
            laplacian.var()
        ),
        "dark_pixel_fraction": float(
            np.mean(image <= 10)
        ),
        "bright_pixel_fraction": float(
            np.mean(image >= 245)
        )
    }


def annotation_metrics(annotation):
    mask = (annotation > 0).astype(np.uint8)

    count, _, stats, _ = (
        cv2.connectedComponentsWithStats(
            mask,
            connectivity=8
        )
    )

    component_areas = (
        stats[1:, cv2.CC_STAT_AREA]
        if count > 1
        else np.array([], dtype=int)
    )

    contours, _ = cv2.findContours(
        mask,
        cv2.RETR_LIST,
        cv2.CHAIN_APPROX_NONE
    )

    return {
        "annotation_pixels": int(mask.sum()),
        "annotation_components": int(count - 1),
        "largest_component_pixels": int(
            component_areas.max()
            if len(component_areas) else 0
        ),
        "contour_count": len(contours),
        "empty_annotation": bool(
            mask.sum() == 0
        )
    }


def validate_csv(path, required_columns):
    if not path.exists():
        raise FileNotFoundError(path)

    df = pd.read_csv(path)

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"{path.name}: Missing columns {missing}"
        )

    df["filename"] = (
        df["filename"]
        .astype("string")
        .str.strip()
    )

    numeric_columns = [
        col for col in required_columns
        if col != "filename"
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )

    return df


# ============================================
# 3. LOAD DATASET
# ============================================

print("\n===== FETALMETRICS-AI DATA AUDIT =====")

train_df = validate_csv(
    TRAIN_CSV,
    REQUIRED_TRAIN
)

test_df = validate_csv(
    TEST_CSV,
    REQUIRED_TEST
)

train_images = build_lookup(TRAIN_DIR)
annotations = build_lookup(
    TRAIN_DIR,
    annotations=True
)
test_images = build_lookup(TEST_DIR)

print("Training CSV rows:", len(train_df))
print("Training image files:", len(train_images))
print("Annotation files:", len(annotations))
print("Test CSV rows:", len(test_df))
print("Test image files:", len(test_images))


# ============================================
# 4. DATASET VALIDATION
# ============================================

issues = []

for split, df in [
    ("train", train_df),
    ("test", test_df)
]:
    duplicates = df[
        df["filename"].duplicated(keep=False)
    ]

    for name in duplicates["filename"].dropna():
        issues.append({
            "split": split,
            "filename": str(name),
            "issue": "duplicate_csv_filename"
        })

    for col in df.columns:
        missing_rows = df[df[col].isna()]

        for _, row in missing_rows.iterrows():
            issues.append({
                "split": split,
                "filename": str(row["filename"]),
                "issue": f"missing_or_invalid_{col}"
            })

    for col in [
        c for c in df.columns
        if c != "filename"
    ]:
        invalid = df[
            df[col].notna() &
            (df[col] <= 0)
        ]

        for _, row in invalid.iterrows():
            issues.append({
                "split": split,
                "filename": str(row["filename"]),
                "issue": f"nonpositive_{col}"
            })


# ============================================
# 5. AUDIT TRAINING IMAGES
# ============================================

records = []
seen_hashes = {}

for idx, row in train_df.iterrows():

    name = row["filename"]

    if pd.isna(name):
        continue

    name = str(name)
    image_path = train_images.get(name)

    if image_path is None:
        issues.append({
            "split": "train",
            "filename": name,
            "issue": "missing_image"
        })
        continue

    annotation_name = (
        Path(name).stem + "_Annotation.png"
    )
    annotation_path = annotations.get(
        annotation_name
    )

    if annotation_path is None:
        issues.append({
            "split": "train",
            "filename": name,
            "issue": "missing_annotation"
        })
        continue

    try:
        image = load_grayscale(image_path)
        annotation = load_grayscale(
            annotation_path
        )

        if image.shape != annotation.shape:
            issues.append({
                "split": "train",
                "filename": name,
                "issue": "dimension_mismatch"
            })
            continue

        sha = image_hash(image_path)

        if sha in seen_hashes:
            issues.append({
                "split": "train",
                "filename": name,
                "issue": (
                    "duplicate_file_content_with_"
                    + seen_hashes[sha]
                )
            })
        else:
            seen_hashes[sha] = name

        ann_metrics = annotation_metrics(
            annotation
        )

        if ann_metrics["empty_annotation"]:
            issues.append({
                "split": "train",
                "filename": name,
                "issue": "empty_annotation"
            })

        records.append({
            "filename": name,
            "image_path": str(image_path),
            "annotation_path": str(
                annotation_path
            ),
            "sha256": sha,
            "width": image.shape[1],
            "height": image.shape[0],
            "pixel_size_mm": row[
                "pixel size(mm)"
            ],
            "reference_hc_mm": row[
                "head circumference (mm)"
            ],
            **quality_metrics(image),
            **ann_metrics
        })

    except Exception as exc:
        issues.append({
            "split": "train",
            "filename": name,
            "issue": f"read_error: {exc}"
        })

    if (idx + 1) % 100 == 0:
        print(
            f"Training images processed: "
            f"{idx + 1}/{len(train_df)}"
        )


# ============================================
# 6. AUDIT TEST IMAGES
# ============================================

test_records = []

for _, row in test_df.iterrows():

    name = row["filename"]

    if pd.isna(name):
        continue

    name = str(name)
    path = test_images.get(name)

    if path is None:
        issues.append({
            "split": "test",
            "filename": name,
            "issue": "missing_image"
        })
        continue

    try:
        image = load_grayscale(path)
        sha = image_hash(path)

        if sha in seen_hashes:
            issues.append({
                "split": "test",
                "filename": name,
                "issue": (
                    "duplicate_file_content_with_"
                    + seen_hashes[sha]
                )
            })
        else:
            seen_hashes[sha] = name

        test_records.append({
            "filename": name,
            "image_path": str(path),
            "sha256": sha,
            "width": image.shape[1],
            "height": image.shape[0],
            "pixel_size_mm": row[
                "pixel size(mm)"
            ],
            **quality_metrics(image)
        })

    except Exception as exc:
        issues.append({
            "split": "test",
            "filename": name,
            "issue": f"read_error: {exc}"
        })


# ============================================
# 7. CHECK UNREFERENCED FILES
# ============================================

train_names = set(
    train_df["filename"].dropna().astype(str)
)
test_names = set(
    test_df["filename"].dropna().astype(str)
)

for name in train_images.keys() - train_names:
    issues.append({
        "split": "train",
        "filename": name,
        "issue": "image_not_in_csv"
    })

for name in test_images.keys() - test_names:
    issues.append({
        "split": "test",
        "filename": name,
        "issue": "image_not_in_csv"
    })

expected_ann_names = {
    Path(name).stem + "_Annotation.png"
    for name in train_names
}

for name in annotations.keys() - expected_ann_names:
    issues.append({
        "split": "train",
        "filename": name,
        "issue": "annotation_not_in_csv"
    })


# ============================================
# 8. EXPORT REPORTS
# ============================================

report = pd.DataFrame(records)
test_report = pd.DataFrame(test_records)

issue_report = pd.DataFrame(
    issues,
    columns=["split", "filename", "issue"]
)

report.to_csv(
    OUTPUT_DIR / "training_audit.csv",
    index=False
)

test_report.to_csv(
    OUTPUT_DIR / "test_audit.csv",
    index=False
)

issue_report.to_csv(
    OUTPUT_DIR / "audit_issues.csv",
    index=False
)


# ============================================
# 9. RESULTS SUMMARY
# ============================================

print("\n========== AUDIT RESULTS ==========")

print("Training images successfully audited:",
      len(report))

print("Test images successfully audited:",
      len(test_report))

print("Total issues flagged:",
      len(issue_report))

if not issue_report.empty:
    print("\nISSUE TYPES")
    print(
        issue_report["issue"]
        .value_counts()
        .head(20)
        .to_string()
    )

if not report.empty:
    print("\nTRAINING DATA STATISTICS")

    columns = [
        "pixel_size_mm",
        "reference_hc_mm",
        "brightness_mean",
        "contrast_std",
        "laplacian_variance",
        "annotation_pixels",
        "annotation_components"
    ]

    print(
        report[columns]
        .describe()
        .round(3)
        .to_string()
    )

    print("\nIMAGE DIMENSIONS")
    print(
        report.groupby(
            ["width", "height"]
        ).size().to_string()
    )

print("\nSaved reports:")
print(OUTPUT_DIR / "training_audit.csv")
print(OUTPUT_DIR / "test_audit.csv")
print(OUTPUT_DIR / "audit_issues.csv")

print("\nAUDIT COMPLETED")
print("Original dataset remains unchanged.")
