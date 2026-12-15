
from pathlib import Path
import cv2
import numpy as np
import pandas as pd

# ============================================
# CONFIGURATION
# ============================================

BASE = Path("data/raw")
TRAIN = BASE / "training_set"
CSV_PATH = BASE / "training_set_pixel_size_and_HC.csv"

OUTPUT = Path("outputs/measurement_audit")
OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(CSV_PATH)

required = [
    "filename",
    "pixel size(mm)",
    "head circumference (mm)"
]

for col in required:
    if col not in df.columns:
        raise ValueError(f"Missing CSV column: {col}")

# ============================================
# FIND ANNOTATIONS RECURSIVELY
# ============================================

annotations = {}

for path in TRAIN.rglob("*_Annotation.png"):

    image_name = path.name.replace(
        "_Annotation.png", ".png"
    )

    if image_name in annotations:
        raise ValueError(
            f"Duplicate annotation filename: {image_name}"
        )

    annotations[image_name] = path

print("Annotations discovered:", len(annotations))


# ============================================
# ELLIPSE CIRCUMFERENCE
# ============================================

def ellipse_perimeter(major_mm, minor_mm):
    """
    Ramanujan's second approximation.
    Inputs are FULL ellipse diameters in mm.
    """

    a = max(major_mm, minor_mm) / 2.0
    b = min(major_mm, minor_mm) / 2.0

    if a <= 0 or b <= 0:
        return np.nan

    h = ((a - b) ** 2) / ((a + b) ** 2)

    return float(
        np.pi * (a + b) *
        (
            1.0 +
            (3.0 * h) /
            (10.0 + np.sqrt(4.0 - 3.0 * h))
        )
    )


# ============================================
# PROCESS ALL TRAINING RECORDS
# ============================================

records = []

for index, row in df.iterrows():

    filename = str(row["filename"]).strip()

    pixel_size = pd.to_numeric(
        row["pixel size(mm)"],
        errors="coerce"
    )

    reference_hc = pd.to_numeric(
        row["head circumference (mm)"],
        errors="coerce"
    )

    record = {
        "filename": filename,
        "pixel_size_mm": pixel_size,
        "reference_hc_mm": reference_hc,
        "status": "pending"
    }

    if (
        not np.isfinite(pixel_size)
        or pixel_size <= 0
        or not np.isfinite(reference_hc)
        or reference_hc <= 0
    ):
        record["status"] = "invalid_metadata"
        records.append(record)
        continue

    annotation_path = annotations.get(filename)

    if annotation_path is None:
        record["status"] = "missing_annotation"
        records.append(record)
        continue

    annotation = cv2.imread(
        str(annotation_path),
        cv2.IMREAD_GRAYSCALE
    )

    if annotation is None:
        record["status"] = "unreadable_annotation"
        records.append(record)
        continue

    # Annotation is an ellipse OUTLINE.
    # Extract nonzero pixels as candidate points.
    y, x = np.where(annotation > 0)

    if len(x) < 5:
        record["status"] = "insufficient_points"
        records.append(record)
        continue

    points = np.column_stack(
        (x, y)
    ).astype(np.float32)

    try:
        # Fit ellipse to annotation pixel coordinates
        ellipse = cv2.fitEllipse(
            points.reshape(-1, 1, 2)
        )

        (center_x, center_y), axes, angle = ellipse

        major_px = float(max(axes))
        minor_px = float(min(axes))

        major_mm = major_px * float(pixel_size)
        minor_mm = minor_px * float(pixel_size)

        calculated_hc = ellipse_perimeter(
            major_mm,
            minor_mm
        )

        if not np.isfinite(calculated_hc):
            record["status"] = "invalid_ellipse"
            records.append(record)
            continue

        signed_error = (
            calculated_hc - float(reference_hc)
        )

        record.update({
            "status": "ok",
            "calculated_hc_mm": calculated_hc,
            "signed_error_mm": signed_error,
            "absolute_error_mm": abs(signed_error),
            "major_diameter_px": major_px,
            "minor_diameter_px": minor_px,
            "major_diameter_mm": major_mm,
            "minor_diameter_mm": minor_mm,
            "center_x": center_x,
            "center_y": center_y,
            "ellipse_angle_deg": angle,
            "annotation_points": len(points)
        })

    except cv2.error as error:
        record["status"] = "ellipse_fit_failed"
        record["error_message"] = str(error)

    records.append(record)

    if (index + 1) % 100 == 0:
        print(
            f"Processed {index + 1}/{len(df)}"
        )


# ============================================
# EXPORT RESULTS
# ============================================

results = pd.DataFrame(records)

output_csv = OUTPUT / "measurement_audit.csv"

results.to_csv(
    output_csv,
    index=False
)

valid = results[
    results["status"] == "ok"
].copy()

failed = results[
    results["status"] != "ok"
].copy()

failed.to_csv(
    OUTPUT / "failed_measurements.csv",
    index=False
)


# ============================================
# SUMMARY
# ============================================

print("\n====================================")
print("HC18 MEASUREMENT AUDIT")
print("====================================")

print("Total records:", len(results))
print("Successful ellipse fits:", len(valid))
print("Failed cases:", len(failed))

print("\nSTATUS COUNTS")
print(results["status"].value_counts().to_string())

if not valid.empty:

    absolute_errors = valid[
        "absolute_error_mm"
    ].to_numpy()

    signed_errors = valid[
        "signed_error_mm"
    ].to_numpy()

    print("\nMEASUREMENT AGREEMENT")

    print(
        "Mean Absolute Difference (mm):",
        round(float(absolute_errors.mean()), 4)
    )

    print(
        "Median Absolute Difference (mm):",
        round(float(np.median(absolute_errors)), 4)
    )

    print(
        "95th Percentile Error (mm):",
        round(float(np.percentile(absolute_errors, 95)), 4)
    )

    print(
        "Maximum Absolute Difference (mm):",
        round(float(absolute_errors.max()), 4)
    )

    print(
        "Mean Signed Difference (mm):",
        round(float(signed_errors.mean()), 4)
    )

    print("\nCASES ABOVE THRESHOLDS")

    for threshold in [1, 2, 5, 10]:

        count = int(
            (absolute_errors > threshold).sum()
        )

        print(f"> {threshold} mm: {count}")

    print("\nTOP 10 LARGEST DISAGREEMENTS")

    print(
        valid.sort_values(
            "absolute_error_mm",
            ascending=False
        )[
            [
                "filename",
                "reference_hc_mm",
                "calculated_hc_mm",
                "absolute_error_mm"
            ]
        ]
        .head(10)
        .round(4)
        .to_string(index=False)
    )

print("\nSaved reports:")
print(output_csv)
print(OUTPUT / "failed_measurements.csv")

print("\nOriginal dataset unchanged.")
print("MEASUREMENT AUDIT COMPLETED")
