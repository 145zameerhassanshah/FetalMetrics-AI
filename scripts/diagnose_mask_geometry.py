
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
PREVIOUS = ROOT / "outputs/unet_evaluation/validation_predictions.csv"

OUT = ROOT / "outputs/geometry_diagnostics"
OVERLAYS = OUT / "overlays"
OVERLAYS.mkdir(parents=True, exist_ok=True)

torch.set_num_threads(max(1, min(4, os.cpu_count() or 1)))

# ==========================================
# SAME ARCHITECTURE AS BASELINE B0
# ==========================================

class DoubleConv(nn.Module):
    def __init__(self, in_ch, out_ch):
        super().__init__()
        self.layers = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, 3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, 3, padding=1),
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
            mode="bilinear",
            align_corners=False
        )
        d2 = self.dec2(torch.cat([d2, e2], dim=1))

        d1 = F.interpolate(
            d2, size=e1.shape[2:],
            mode="bilinear",
            align_corners=False
        )
        d1 = self.dec1(torch.cat([d1, e1], dim=1))

        return self.output(d1)


# ==========================================
# GEOMETRY FUNCTIONS
# ==========================================

def ellipse_from_outline(annotation):
    y, x = np.where(annotation > 0)

    if len(x) < 5:
        return None

    pts = np.column_stack([x, y]).astype(np.float32)
    return cv2.fitEllipse(pts.reshape(-1, 1, 2))


def ellipse_from_mask(mask):
    binary = (mask > 0).astype(np.uint8)

    n, labels, stats, _ = cv2.connectedComponentsWithStats(
        binary, connectivity=8
    )

    if n <= 1:
        return None, 0, 0

    areas = stats[1:, cv2.CC_STAT_AREA]
    largest_idx = int(np.argmax(areas)) + 1

    component = (labels == largest_idx).astype(np.uint8)

    contours, _ = cv2.findContours(
        component,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_NONE
    )

    if not contours:
        return None, 0, n - 1

    contour = max(contours, key=cv2.contourArea)

    if len(contour) < 5:
        return None, int(component.sum()), n - 1

    return (
        cv2.fitEllipse(contour),
        int(component.sum()),
        n - 1
    )


def perimeter_mm(ellipse, pixel_size):
    if ellipse is None:
        return np.nan

    _, axes, _ = ellipse
    a = max(axes) * pixel_size / 2
    b = min(axes) * pixel_size / 2

    if a <= 0 or b <= 0:
        return np.nan

    h = ((a - b) / (a + b)) ** 2

    return float(
        np.pi * (a + b) *
        (1 + 3 * h / (10 + np.sqrt(4 - 3 * h)))
    )


def ellipse_mask(shape, ellipse):
    mask = np.zeros(shape, dtype=np.uint8)
    if ellipse is not None:
        cv2.ellipse(mask, ellipse, 1, -1)
    return mask


def dice(a, b):
    a = a.astype(bool)
    b = b.astype(bool)
    denominator = a.sum() + b.sum()

    if denominator == 0:
        return 1.0

    return float(2 * np.logical_and(a, b).sum() / denominator)


def resolve(value):
    p = Path(str(value))
    return p if p.is_absolute() else ROOT / p


# ==========================================
# LOAD CHECKPOINT AND VALIDATION DATA
# ==========================================

checkpoint = torch.load(
    CHECKPOINT, map_location="cpu", weights_only=True
)

size = int(checkpoint["image_size"])

model = SmallUNet()
model.load_state_dict(checkpoint["model_state_dict"])
model.eval()

df = pd.read_csv(MANIFEST)
validation = df[df.final_split == "validation"].copy()

previous = pd.read_csv(PREVIOUS)

assert len(validation) == 79
assert previous.filename.is_unique
assert set(validation.filename) == set(previous.filename)

previous = previous.set_index("filename")

print("\n===== D1 MASK / ELLIPSE DIAGNOSTICS =====")
print("Checkpoint epoch:", checkpoint["epoch"])
print("Validation images:", len(validation))

results = []

# ==========================================
# PROCESS VALIDATION CASES
# ==========================================

for index, (_, row) in enumerate(validation.iterrows(), 1):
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
        raise ValueError(f"Unreadable data: {name}")

    if image.shape != annotation.shape:
        raise ValueError(f"Shape mismatch: {name}")

    h, w = image.shape

    reference_ellipse = ellipse_from_outline(annotation)

    if reference_ellipse is None:
        raise ValueError(f"Invalid annotation: {name}")

    reference_mask = ellipse_mask(image.shape, reference_ellipse)

    resized = cv2.resize(
        image, (size, size),
        interpolation=cv2.INTER_AREA
    )

    tensor = torch.from_numpy(
        resized.astype(np.float32) / 255
    )[None, None]

    with torch.inference_mode():
        probabilities = torch.sigmoid(
            model(tensor)
        )[0, 0].numpy()

    predicted_small = (probabilities > 0.5).astype(np.uint8)

    predicted_original = cv2.resize(
        predicted_small, (w, h),
        interpolation=cv2.INTER_NEAREST
    )

    predicted_ellipse, component_area, n_components = (
        ellipse_from_mask(predicted_original)
    )

    pixel_size = float(row["pixel size(mm)"])
    reference_hc = float(row["head circumference (mm)"])

    reference_area = int(reference_mask.sum())
    predicted_area = int(predicted_original.sum())

    predicted_hc = perimeter_mm(predicted_ellipse, pixel_size)
    fitted_reference_hc = perimeter_mm(
        reference_ellipse, pixel_size
    )

    error = (
        abs(predicted_hc - reference_hc)
        if np.isfinite(predicted_hc)
        else np.nan
    )

    center_distance_mm = np.nan
    major_ratio = np.nan
    minor_ratio = np.nan

    if predicted_ellipse is not None:
        pred_center, pred_axes, _ = predicted_ellipse
        ref_center, ref_axes, _ = reference_ellipse

        center_distance_mm = float(
            np.linalg.norm(
                np.array(pred_center) - np.array(ref_center)
            ) * pixel_size
        )

        major_ratio = max(pred_axes) / max(ref_axes)
        minor_ratio = min(pred_axes) / min(ref_axes)

    results.append({
        "filename": name,
        "reference_hc_mm": reference_hc,
        "predicted_hc_mm": predicted_hc,
        "absolute_error_mm": error,
        "signed_error_mm": predicted_hc - reference_hc,
        "reference_fit_error_mm": abs(
            fitted_reference_hc - reference_hc
        ),
        "dice_original": dice(
            predicted_original, reference_mask
        ),
        "reference_area_px": reference_area,
        "predicted_area_px": predicted_area,
        "largest_component_area_px": component_area,
        "area_ratio": (
            predicted_area / reference_area
            if reference_area else np.nan
        ),
        "largest_component_fraction": (
            component_area / predicted_area
            if predicted_area else np.nan
        ),
        "number_of_components": n_components,
        "major_axis_ratio": major_ratio,
        "minor_axis_ratio": minor_ratio,
        "center_distance_mm": center_distance_mm,
        "original_width": w,
        "original_height": h
    })

    # Save diagnostic overlays for worst, high-Dice/
    # high-error, and good reference cases.
    priority = {
        "673_HC.png",
        "196_HC.png",
        "133_3HC.png",
        "100_2HC.png",
        "257_HC.png",
        "756_HC.png",
        "407_HC.png",
        "772_HC.png"
    }

    if name in priority:
        overlay = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)

        # Reference ellipse = GREEN
        cv2.ellipse(
            overlay, reference_ellipse,
            (0, 255, 0), 2
        )

        # Predicted ellipse = RED
        if predicted_ellipse is not None:
            cv2.ellipse(
                overlay, predicted_ellipse,
                (0, 0, 255), 2
            )

        masks_view = np.zeros((h, w, 3), dtype=np.uint8)
        masks_view[reference_mask > 0] = (0, 180, 0)

        pred_only = (
            (predicted_original > 0)
            & (reference_mask == 0)
        )
        masks_view[pred_only] = (0, 0, 255)

        image_bgr = cv2.cvtColor(
            image, cv2.COLOR_GRAY2BGR
        )

        combined = np.hstack([
            image_bgr,
            overlay,
            masks_view
        ])

        cv2.imwrite(
            str(OVERLAYS / f"diagnostic_{name}"),
            combined
        )

    print(
        f"[{index:02d}/79] {name} | "
        f"Area ratio={predicted_area / reference_area:.3f} | "
        f"HC Error={error:.2f} mm",
        flush=True
    )

# ==========================================
# SAVE AND VERIFY RESULTS
# ==========================================

report = pd.DataFrame(results)

report.to_csv(
    OUT / "geometry_diagnostics.csv",
    index=False
)

comparison = report.set_index("filename").join(
    previous[
        ["predicted_hc_mm", "absolute_error_mm"]
    ],
    rsuffix="_previous"
)

differences = (
    comparison["predicted_hc_mm"]
    - comparison["predicted_hc_mm_previous"]
).abs()

if differences.isna().any():
    raise ValueError(
        "Some predictions cannot be compared"
    )

print("\n===== REPRODUCIBILITY CHECK =====")
print("Max difference vs prior HC predictions:",
      round(float(differences.max()), 6), "mm")

print("\n===== GEOMETRY DIAGNOSTICS =====")

print("Mean predicted/reference area ratio:",
      round(report.area_ratio.mean(), 4))

print("Median area ratio:",
      round(report.area_ratio.median(), 4))

print("Images with area ratio > 1.2:",
      int((report.area_ratio > 1.2).sum()))

print("Mean major-axis ratio:",
      round(report.major_axis_ratio.mean(), 4))

print("Mean minor-axis ratio:",
      round(report.minor_axis_ratio.mean(), 4))

print("Mean center displacement (mm):",
      round(report.center_distance_mm.mean(), 4))

print("Mean largest component fraction:",
      round(report.largest_component_fraction.mean(), 4))

print("Mean reference annotation fitting error (mm):",
      round(report.reference_fit_error_mm.mean(), 5))

print("\n===== WORST 10 CASES =====")
print(
    report.nlargest(
        10, "absolute_error_mm"
    )[[
        "filename",
        "absolute_error_mm",
        "area_ratio",
        "major_axis_ratio",
        "minor_axis_ratio",
        "center_distance_mm",
        "number_of_components"
    ]].round(3).to_string(index=False)
)

print("\nSaved:", OUT)
print("D1 DIAGNOSTICS COMPLETE")
