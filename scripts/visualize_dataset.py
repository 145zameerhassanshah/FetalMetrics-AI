
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ==========================================
# 1. DATASET PATHS
# ==========================================

BASE = Path("data/raw")

TRAIN = BASE / "training_set" / "training_set"

CSV_PATH = BASE / "training_set_pixel_size_and_HC.csv"

OUTPUT_DIR = Path("outputs/visualizations")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. LOAD DATASET CSV
# ==========================================

if not CSV_PATH.exists():
    raise FileNotFoundError(
        f"Training CSV not found: {CSV_PATH}"
    )

if not TRAIN.exists():
    raise FileNotFoundError(
        f"Training folder not found: {TRAIN}"
    )

df = pd.read_csv(CSV_PATH)

print("Total training records:", len(df))
print("CSV columns:", df.columns.tolist())


# ==========================================
# 3. SELECT RANDOM SAMPLES
# ==========================================

NUM_SAMPLES = 5

samples = df.sample(
    n=NUM_SAMPLES,
    random_state=42
)

fig, axes = plt.subplots(
    NUM_SAMPLES,
    3,
    figsize=(14, 18)
)


# ==========================================
# 4. LOAD AND VISUALIZE IMAGES
# ==========================================

for i, (_, row) in enumerate(samples.iterrows()):

    filename = str(row["filename"]).strip()

    image_path = TRAIN / filename

    annotation_path = TRAIN / filename.replace(
        ".png",
        "_Annotation.png"
    )

    # Check files exist
    if not image_path.exists():
        raise FileNotFoundError(
            f"Ultrasound image missing: {image_path}"
        )

    if not annotation_path.exists():
        raise FileNotFoundError(
            f"Annotation missing: {annotation_path}"
        )

    # Load original ultrasound
    image = cv2.imread(
        str(image_path),
        cv2.IMREAD_GRAYSCALE
    )

    # Load expert annotation
    annotation = cv2.imread(
        str(annotation_path),
        cv2.IMREAD_GRAYSCALE
    )

    if image is None:
        raise ValueError(
            f"Cannot read ultrasound: {filename}"
        )

    if annotation is None:
        raise ValueError(
            f"Cannot read annotation: {filename}"
        )

    # Verify identical dimensions
    if image.shape != annotation.shape:
        raise ValueError(
            f"Shape mismatch for {filename}: "
            f"{image.shape} vs {annotation.shape}"
        )

    # ======================================
    # 5. CREATE RED ANNOTATION OVERLAY
    # ======================================

    overlay = cv2.cvtColor(
        image,
        cv2.COLOR_GRAY2RGB
    )

    mask = annotation > 0

    red_color = np.array(
        [255, 0, 0],
        dtype=np.float32
    )

    overlay[mask] = (
        0.6 * overlay[mask].astype(np.float32)
        + 0.4 * red_color
    ).astype(np.uint8)

    # ======================================
    # 6. DISPLAY THREE COLUMNS
    # ======================================

    axes[i, 0].imshow(
        image,
        cmap="gray"
    )

    axes[i, 0].set_title(
        f"Original Ultrasound\n{filename}",
        fontsize=11
    )

    axes[i, 1].imshow(
        annotation,
        cmap="gray"
    )

    axes[i, 1].set_title(
        "Expert Annotation",
        fontsize=11
    )

    axes[i, 2].imshow(overlay)

    hc = float(row["head circumference (mm)"])

    pixel_size = float(row["pixel size(mm)"])

    axes[i, 2].set_title(
        f"Annotation Overlay\n"
        f"HC: {hc:.2f} mm | "
        f"Pixel: {pixel_size:.4f} mm",
        fontsize=10
    )

    for ax in axes[i]:
        ax.axis("off")

    print(
        f"[{i + 1}/{NUM_SAMPLES}] "
        f"Loaded: {filename} | "
        f"HC: {hc:.2f} mm"
    )


# ==========================================
# 7. SAVE VISUALIZATION
# ==========================================

plt.suptitle(
    "FetalMetrics-AI | HC18 Dataset Visualization",
    fontsize=16,
    fontweight="bold"
)

plt.tight_layout(
    rect=[0, 0, 1, 0.97]
)

OUTPUT_PATH = OUTPUT_DIR / "hc18_samples.png"

plt.savefig(
    OUTPUT_PATH,
    dpi=200,
    bbox_inches="tight"
)

print("\n======================================")
print("DATASET VISUALIZATION SUCCESSFUL")
print("======================================")

print(f"Samples visualized: {NUM_SAMPLES}")
print(f"Output saved: {OUTPUT_PATH}")

plt.show()
plt.close(fig)
