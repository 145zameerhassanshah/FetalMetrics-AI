
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / (
    "outputs/unet_evaluation/validation_predictions.csv"
)

OUT = ROOT / "outputs/failure_analysis"
OUT.mkdir(parents=True, exist_ok=True)

if not SOURCE.exists():
    raise FileNotFoundError(
        f"Evaluation CSV missing: {SOURCE}"
    )

df = pd.read_csv(SOURCE)

required = [
    "filename",
    "reference_hc_mm",
    "predicted_hc_mm",
    "signed_error_mm",
    "absolute_error_mm",
    "dice",
    "status"
]

missing = set(required) - set(df.columns)

if missing:
    raise ValueError(
        f"Missing columns: {missing}"
    )

print("\n===== FETALMETRICS FAILURE ANALYSIS =====")

valid = df[df.status == "ok"].copy()

valid = valid.dropna(
    subset=[
        "reference_hc_mm",
        "predicted_hc_mm",
        "absolute_error_mm",
        "dice"
    ]
)

if valid.empty:
    raise ValueError("No valid predictions found")

# ======================================
# 1. OVER AND UNDERESTIMATION
# ======================================

valid["calculated_signed_error"] = (
    valid.predicted_hc_mm
    - valid.reference_hc_mm
)

valid["calculated_absolute_error"] = (
    valid.calculated_signed_error.abs()
)

valid["relative_error_percent"] = (
    100 * valid.calculated_absolute_error
    / valid.reference_hc_mm
)

over = int(
    (valid.calculated_signed_error > 0).sum()
)

under = int(
    (valid.calculated_signed_error < 0).sum()
)

exact = int(
    (valid.calculated_signed_error == 0).sum()
)

print("\n===== ERROR DIRECTION =====")

print("Total successful:", len(valid))
print("Overestimated:", over)
print("Underestimated:", under)
print("Exact:", exact)

print(
    "Mean signed error:",
    round(valid.calculated_signed_error.mean(), 3),
    "mm"
)

print(
    "Mean absolute error:",
    round(valid.calculated_absolute_error.mean(), 3),
    "mm"
)

print(
    "Median absolute error:",
    round(valid.calculated_absolute_error.median(), 3),
    "mm"
)

print(
    "P95 absolute error:",
    round(
        np.percentile(
            valid.calculated_absolute_error,
            95
        ),
        3
    ),
    "mm"
)

print(
    "Mean relative error:",
    round(valid.relative_error_percent.mean(), 3),
    "%"
)

# ======================================
# 2. SEGMENTATION VS HC ERROR
# ======================================

pearson = valid["dice"].corr(
    valid["calculated_absolute_error"],
    method="pearson"
)

spearman = valid["dice"].corr(
    valid["calculated_absolute_error"],
    method="spearman"
)

print("\n===== DICE VS HC ERROR =====")

print("Pearson correlation:", round(pearson, 4))
print("Spearman correlation:", round(spearman, 4))

# ======================================
# 3. ERROR GROUPS
# ======================================

valid["error_group"] = pd.cut(
    valid.calculated_absolute_error,
    bins=[
        -np.inf, 5, 10, 20, np.inf
    ],
    labels=[
        "0-5 mm",
        "5-10 mm",
        "10-20 mm",
        ">20 mm"
    ]
)

print("\n===== ERROR GROUPS =====")

print(
    valid.error_group.value_counts()
    .sort_index()
    .to_string()
)

# ======================================
# 4. ERROR BY FETAL HC SIZE
# ======================================

valid["hc_size_group"] = pd.cut(
    valid.reference_hc_mm,
    bins=[
        0, 100, 150, 200, 250, np.inf
    ],
    labels=[
        "<=100 mm",
        "100-150 mm",
        "150-200 mm",
        "200-250 mm",
        ">250 mm"
    ]
)

size_summary = valid.groupby(
    "hc_size_group",
    observed=True
).agg(
    cases=("filename", "count"),
    mean_hc_error_mm=(
        "calculated_absolute_error",
        "mean"
    ),
    median_hc_error_mm=(
        "calculated_absolute_error",
        "median"
    ),
    mean_dice=("dice", "mean")
)

print("\n===== ERROR BY HC SIZE =====")
print(size_summary.round(3).to_string())

size_summary.to_csv(
    OUT / "errors_by_hc_size.csv"
)

# ======================================
# 5. IDENTIFY WORST/BEST CASES
# ======================================

worst = valid.nlargest(
    15,
    "calculated_absolute_error"
)

best = valid.nsmallest(
    15,
    "calculated_absolute_error"
)

worst.to_csv(
    OUT / "worst_15_cases.csv",
    index=False
)

best.to_csv(
    OUT / "best_15_cases.csv",
    index=False
)

print("\n===== WORST 10 CASES =====")

print(
    worst[
        [
            "filename",
            "reference_hc_mm",
            "predicted_hc_mm",
            "calculated_absolute_error",
            "dice"
        ]
    ].head(10).round(3).to_string(index=False)
)

# ======================================
# 6. DICE VS ERROR PLOT
# ======================================

plt.figure(figsize=(8, 5))

plt.scatter(
    valid.dice,
    valid.calculated_absolute_error,
    alpha=0.7
)

plt.axhline(
    y=10,
    linestyle="--",
    label="10 mm threshold"
)

plt.xlabel("Segmentation Dice")
plt.ylabel("Absolute HC Error (mm)")
plt.title("B0: Dice vs HC Error")
plt.grid(alpha=0.25)
plt.legend()
plt.tight_layout()

plt.savefig(
    OUT / "dice_vs_hc_error.png",
    dpi=200
)

plt.close()

# ======================================
# 7. REFERENCE VS PREDICTED HC
# ======================================

plt.figure(figsize=(7, 6))

plt.scatter(
    valid.reference_hc_mm,
    valid.predicted_hc_mm,
    alpha=0.7
)

low = min(
    valid.reference_hc_mm.min(),
    valid.predicted_hc_mm.min()
)

high = max(
    valid.reference_hc_mm.max(),
    valid.predicted_hc_mm.max()
)

plt.plot(
    [low, high],
    [low, high],
    linestyle="--",
    label="Perfect agreement"
)

plt.xlabel("Reference HC (mm)")
plt.ylabel("Predicted HC (mm)")
plt.title("B0: HC Measurement Agreement")
plt.legend()
plt.grid(alpha=0.25)
plt.tight_layout()

plt.savefig(
    OUT / "hc_agreement.png",
    dpi=200
)

plt.close()

# ======================================
# 8. SAVE SUMMARY
# ======================================

summary = {
    "cases": len(valid),
    "overestimated": over,
    "underestimated": under,
    "mean_signed_error_mm": (
        valid.calculated_signed_error.mean()
    ),
    "mae_mm": (
        valid.calculated_absolute_error.mean()
    ),
    "median_ae_mm": (
        valid.calculated_absolute_error.median()
    ),
    "p95_ae_mm": np.percentile(
        valid.calculated_absolute_error,
        95
    ),
    "mean_relative_error_percent": (
        valid.relative_error_percent.mean()
    ),
    "dice_error_pearson": pearson,
    "dice_error_spearman": spearman
}

pd.DataFrame(
    [summary]
).to_csv(
    OUT / "summary.csv",
    index=False
)

valid.to_csv(
    OUT / "classified_errors.csv",
    index=False
)

print("\n================================")
print("FAILURE ANALYSIS COMPLETED")
print("================================")

print("Reports saved:", OUT)
