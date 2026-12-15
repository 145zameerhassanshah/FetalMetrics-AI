
from pathlib import Path
import os
import cv2
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]

MANIFEST = ROOT / "outputs/dataset_splits/final_training_manifest.csv"
CHECKPOINT = ROOT / "outputs/unet_baseline/best_unet.pt"
BASELINE = ROOT / "outputs/unet_evaluation/validation_predictions.csv"

OUT = ROOT / "outputs/threshold_diagnostics"
OUT.mkdir(parents=True, exist_ok=True)

THRESHOLDS = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8]

torch.set_num_threads(max(1, min(4, os.cpu_count() or 1)))


# ====================================
# ORIGINAL SMALL U-NET ARCHITECTURE
# ====================================

class DoubleConv(nn.Module):
    def __init__(self, a, b):
        super().__init__()
        self.layers = nn.Sequential(
            nn.Conv2d(a, b, 3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(b, b, 3, padding=1),
            nn.ReLU(inplace=True)
        )

    def forward(self, x):
        return self.layers(x)


class SmallUNet(nn.Module):
    def __init__(self):
        super().__init__()

        self.enc1 = DoubleConv(1, 8)
        self.enc2 = DoubleConv(8, 16)
        self.bottleneck = DoubleConv(16, 32)

        self.pool = nn.MaxPool2d(2)

        self.dec2 = DoubleConv(48, 16)
        self.dec1 = DoubleConv(24, 8)

        self.output = nn.Conv2d(8, 1, 1)

    def forward(self, x):
        e1 = self.enc1(x)
        e2 = self.enc2(self.pool(e1))
        b = self.bottleneck(self.pool(e2))

        d2 = F.interpolate(
            b, size=e2.shape[2:],
            mode="bilinear", align_corners=False
        )

        d2 = self.dec2(torch.cat([d2, e2], dim=1))

        d1 = F.interpolate(
            d2, size=e1.shape[2:],
            mode="bilinear", align_corners=False
        )

        d1 = self.dec1(torch.cat([d1, e1], dim=1))
        return self.output(d1)


# ====================================
# MEASUREMENT HELPERS
# ====================================

def resolve(value):
    path = Path(str(value))
    return path if path.is_absolute() else ROOT / path


def perimeter(ellipse, pixel_size):
    if ellipse is None:
        return np.nan

    axes = ellipse[1]
    a = max(axes) * pixel_size / 2.0
    b = min(axes) * pixel_size / 2.0

    if a <= 0 or b <= 0:
        return np.nan

    h = ((a - b) / (a + b)) ** 2

    return float(
        np.pi * (a + b) *
        (1 + 3 * h / (10 + np.sqrt(4 - 3 * h)))
    )


def predicted_ellipse(mask):
    n, labels, stats, _ = cv2.connectedComponentsWithStats(
        mask.astype(np.uint8), connectivity=8
    )

    if n <= 1:
        return None

    largest = 1 + np.argmax(
        stats[1:, cv2.CC_STAT_AREA]
    )

    component = (labels == largest).astype(np.uint8)

    contours, _ = cv2.findContours(
        component,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_NONE
    )

    if not contours:
        return None

    contour = max(contours, key=cv2.contourArea)

    return cv2.fitEllipse(contour) if len(contour) >= 5 else None


def reference_mask(annotation):
    y, x = np.where(annotation > 0)

    points = np.column_stack([x, y]).astype(np.float32)
    ellipse = cv2.fitEllipse(points.reshape(-1, 1, 2))

    mask = np.zeros_like(annotation, dtype=np.uint8)
    cv2.ellipse(mask, ellipse, 1, -1)

    return mask


def dice_score(a, b):
    a = a.astype(bool)
    b = b.astype(bool)

    total = a.sum() + b.sum()

    return (
        float(2 * np.logical_and(a, b).sum() / total)
        if total else 1.0
    )


# ====================================
# LOAD MODEL
# ====================================

checkpoint = torch.load(
    CHECKPOINT, map_location="cpu", weights_only=True
)

size = int(checkpoint["image_size"])

model = SmallUNet()
model.load_state_dict(checkpoint["model_state_dict"])
model.eval()

df = pd.read_csv(MANIFEST)
val = df[df.final_split == "validation"].copy()

assert len(val) == 79

baseline = pd.read_csv(BASELINE).set_index("filename")

results = []

print("\n===== D2 THRESHOLD DIAGNOSTICS =====")

# ====================================
# EVALUATE EACH IMAGE
# ====================================

for index, (_, row) in enumerate(val.iterrows(), 1):
    name = str(row["filename"])

    image = cv2.imread(
        str(resolve(row["image_path"])),
        cv2.IMREAD_GRAYSCALE
    )

    annotation = cv2.imread(
        str(resolve(row["annotation_path"])),
        cv2.IMREAD_GRAYSCALE
    )

    if image is None or annotation is None:
        raise ValueError(f"Unreadable: {name}")

    if image.shape != annotation.shape:
        raise ValueError(f"Dimension mismatch: {name}")

    height, width = image.shape

    resized = cv2.resize(
        image, (size, size),
        interpolation=cv2.INTER_AREA
    )

    tensor = torch.from_numpy(
        resized.astype(np.float32) / 255.0
    )[None, None]

    with torch.inference_mode():
        probability = torch.sigmoid(
            model(tensor)
        )[0, 0].numpy()

    ref_mask = reference_mask(annotation)
    reference_hc = float(row["head circumference (mm)"])
    pixel_size = float(row["pixel size(mm)"])

    for threshold in THRESHOLDS:
        small = (probability > threshold).astype(np.uint8)

        restored = cv2.resize(
            small, (width, height),
            interpolation=cv2.INTER_NEAREST
        )

        ellipse = predicted_ellipse(restored)

        hc = perimeter(ellipse, pixel_size)
        error = abs(hc - reference_hc)

        fitted_area = np.nan

        if ellipse is not None:
            fitted = np.zeros_like(restored)
            cv2.ellipse(fitted, ellipse, 1, -1)
            fitted_area = int(fitted.sum())

        results.append({
            "filename": name,
            "threshold": threshold,
            "reference_hc_mm": reference_hc,
            "predicted_hc_mm": hc,
            "absolute_error_mm": error,
            "signed_error_mm": hc - reference_hc,
            "dice": dice_score(restored, ref_mask),
            "mask_area_ratio": (
                restored.sum() / ref_mask.sum()
            ),
            "ellipse_to_mask_area_ratio": (
                fitted_area / restored.sum()
                if restored.sum() else np.nan
            ),
            "fit_success": bool(np.isfinite(hc))
        })

    print(f"Processed {index}/79: {name}", flush=True)


# ====================================
# COMPARISON & REPRODUCIBILITY
# ====================================

results = pd.DataFrame(results)

results.to_csv(
    OUT / "all_threshold_predictions.csv",
    index=False
)

b0 = results[
    np.isclose(results.threshold, 0.5)
].set_index("filename")

difference = (
    b0.predicted_hc_mm
    - baseline.predicted_hc_mm
).abs()

if difference.isna().any():
    raise ValueError("Missing B0 predictions")

max_difference = float(difference.max())

print("\nB0 reproducibility difference:",
      max_difference, "mm")

if max_difference > 1e-4:
    raise ValueError(
        "B0 reproduction failed; investigate before comparison"
    )

summary_rows = []

for threshold, group in results.groupby("threshold"):
    good = group[group.fit_success]
    errors = good.absolute_error_mm

    summary_rows.append({
        "threshold": threshold,
        "cases": len(group),
        "fit_failures": len(group) - len(good),
        "mean_dice": group.dice.mean(),
        "hc_mae_mm": errors.mean(),
        "median_error_mm": errors.median(),
        "p95_error_mm": (
            np.percentile(errors, 95)
            if len(errors) else np.nan
        ),
        "mean_signed_error_mm": (
            good.signed_error_mm.mean()
        ),
        "errors_gt_20mm": int((errors > 20).sum()),
        "mean_mask_area_ratio": (
            group.mask_area_ratio.mean()
        ),
        "mean_ellipse_to_mask_area_ratio": (
            group.ellipse_to_mask_area_ratio.mean()
        )
    })

summary = pd.DataFrame(summary_rows)

summary.to_csv(
    OUT / "threshold_comparison.csv",
    index=False
)

print("\n===== THRESHOLD COMPARISON =====")
print(summary.round(3).to_string(index=False))

print("\nResults:", OUT)
print("D2 DIAGNOSTICS COMPLETE")
