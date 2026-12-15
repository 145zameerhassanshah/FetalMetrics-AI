
from pathlib import Path
import cv2
import numpy as np
import pandas as pd

MANIFEST = Path(
    "outputs/dataset_splits/final_training_manifest.csv"
)

OUT = Path("outputs/preprocessing")
OUT.mkdir(parents=True, exist_ok=True)

IMAGE_SIZE = (256, 256)

df = pd.read_csv(MANIFEST)

required = [
    "filename",
    "image_path",
    "annotation_path",
    "final_split",
    "use_for_training",
    "pixel size(mm)",
    "head circumference (mm)"
]

for column in required:
    if column not in df.columns:
        raise ValueError(
            f"Missing manifest column: {column}"
        )

def make_filled_mask(annotation):
    y, x = np.where(annotation > 0)

    if len(x) < 5:
        raise ValueError("Insufficient annotation points")

    points = np.column_stack(
        (x, y)
    ).astype(np.float32)

    ellipse = cv2.fitEllipse(
        points.reshape(-1, 1, 2)
    )

    mask = np.zeros(
        annotation.shape,
        dtype=np.uint8
    )

    cv2.ellipse(
        mask,
        ellipse,
        255,
        thickness=-1
    )

    return mask

def preprocess(image, mask):
    image_resized = cv2.resize(
        image,
        IMAGE_SIZE,
        interpolation=cv2.INTER_AREA
    )

    mask_resized = cv2.resize(
        mask,
        IMAGE_SIZE,
        interpolation=cv2.INTER_NEAREST
    )

    image_normalized = (
        image_resized.astype(np.float32)
        / 255.0
    )

    mask_binary = (
        mask_resized > 127
    ).astype(np.uint8)

    return image_normalized, mask_binary

records = []

for index, row in df.iterrows():

    filename = str(row["filename"])
    split = str(row["final_split"])

    image_path = Path(row["image_path"])
    annotation_path = Path(row["annotation_path"])

    image = cv2.imread(
        str(image_path),
        cv2.IMREAD_GRAYSCALE
    )

    annotation = cv2.imread(
        str(annotation_path),
        cv2.IMREAD_GRAYSCALE
    )

    if image is None or annotation is None:
        raise ValueError(
            f"Unreadable image: {filename}"
        )

    if image.shape != annotation.shape:
        raise ValueError(
            f"Shape mismatch: {filename}"
        )

    original_height, original_width = image.shape

    filled_mask = make_filled_mask(annotation)

    image_processed, mask_processed = preprocess(
        image, filled_mask
    )

    if not np.isfinite(image_processed).all():
        raise ValueError(
            f"Nonfinite image: {filename}"
        )

    if mask_processed.sum() == 0:
        raise ValueError(
            f"Empty processed mask: {filename}"
        )

    # Save only development preprocessing previews.
    # Never create holdout visual previews at this stage.
    if split == "train" and len([
        r for r in records
        if r["preview_saved"]
    ]) < 5:

        preview = np.hstack([
            (image_processed * 255).astype(np.uint8),
            (mask_processed * 255).astype(np.uint8)
        ])

        cv2.imwrite(
            str(OUT / f"preview_{filename}"),
            preview
        )

        preview_saved = True

    else:
        preview_saved = False

    records.append({
        "filename": filename,
        "split": split,
        "original_width": original_width,
        "original_height": original_height,
        "processed_width": IMAGE_SIZE[0],
        "processed_height": IMAGE_SIZE[1],
        "pixel_size_mm": row["pixel size(mm)"],
        "reference_hc_mm": row[
            "head circumference (mm)"
        ],
        "mask_area_pixels": int(mask_processed.sum()),
        "preview_saved": preview_saved
    })

    if (index + 1) % 100 == 0:
        print(
            f"Processed {index + 1}/{len(df)}"
        )

report = pd.DataFrame(records)

report.to_csv(
    OUT / "preprocessing_report.csv",
    index=False
)

print("\n===== PREPROCESSING COMPLETE =====")
print("Images checked:", len(report))
print("Output size:", IMAGE_SIZE)

print("\nSplit counts:")
print(report["split"].value_counts())

print("\nMask area statistics:")
print(report["mask_area_pixels"].describe())

print("\nSaved:", OUT)
print("Original dataset unchanged.")
