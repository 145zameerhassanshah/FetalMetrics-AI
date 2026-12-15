
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / (
    "outputs/threshold_diagnostics/"
    "all_threshold_predictions.csv"
)

MANIFEST = ROOT / (
    "outputs/dataset_splits/"
    "final_training_manifest.csv"
)

OUT = ROOT / "outputs/threshold_case_analysis"
OUT.mkdir(parents=True, exist_ok=True)

data = pd.read_csv(SOURCE)
manifest = pd.read_csv(MANIFEST)

required = {
    "filename",
    "threshold",
    "reference_hc_mm",
    "predicted_hc_mm",
    "absolute_error_mm",
    "signed_error_mm",
    "dice",
    "mask_area_ratio",
    "fit_success"
}

missing = required - set(data.columns)

if missing:
    raise ValueError(f"Missing columns: {missing}")

# ==========================================
# 1. EXTRACT THRESHOLD RESULTS
# ==========================================

def get_threshold(threshold, suffix):
    subset = data[
        np.isclose(data["threshold"], threshold)
    ].copy()

    if len(subset) != 79:
        raise ValueError(
            f"Expected 79 cases for {threshold}, "
            f"got {len(subset)}"
        )

    if subset["filename"].duplicated().any():
        raise ValueError("Duplicate prediction filenames")

    columns = [
        "filename",
        "absolute_error_mm",
        "signed_error_mm",
        "predicted_hc_mm",
        "reference_hc_mm",
        "dice",
        "mask_area_ratio",
        "fit_success"
    ]

    subset = subset[columns]

    return subset.rename(
        columns={
            c: f"{c}_{suffix}"
            for c in columns
            if c != "filename"
        }
    )


b0 = get_threshold(0.5, "b0")
d2 = get_threshold(0.8, "d2")

comparison = b0.merge(
    d2,
    on="filename",
    validate="one_to_one"
)

if len(comparison) != 79:
    raise ValueError("Paired-case mismatch")

# Ensure all cases belong to validation.
val = manifest[
    manifest["final_split"] == "validation"
]

if set(comparison.filename) != set(val.filename):
    raise ValueError("Validation case mismatch")

# ==========================================
# 2. COMPARE EACH IMAGE
# ==========================================

comparison["error_reduction_mm"] = (
    comparison["absolute_error_mm_b0"]
    - comparison["absolute_error_mm_d2"]
)

comparison["dice_change"] = (
    comparison["dice_d2"]
    - comparison["dice_b0"]
)

comparison["area_ratio_change"] = (
    comparison["mask_area_ratio_d2"]
    - comparison["mask_area_ratio_b0"]
)

comparison["result"] = np.select(
    [
        comparison.error_reduction_mm > 0.001,
        comparison.error_reduction_mm < -0.001
    ],
    [
        "improved",
        "worsened"
    ],
    default="unchanged"
)

print("\n===== D3 PAIRED THRESHOLD COMPARISON =====")

print("Total cases:", len(comparison))

print(
    "Improved:",
    int((comparison.result == "improved").sum())
)

print(
    "Worsened:",
    int((comparison.result == "worsened").sum())
)

print(
    "Unchanged:",
    int((comparison.result == "unchanged").sum())
)

print(
    "Mean HC error reduction:",
    round(comparison.error_reduction_mm.mean(), 3),
    "mm"
)

print(
    "Median HC error reduction:",
    round(comparison.error_reduction_mm.median(), 3),
    "mm"
)

print(
    "Mean Dice change:",
    round(comparison.dice_change.mean(), 4)
)

# ==========================================
# 3. SIZE-BASED ANALYSIS
# ==========================================

comparison["hc_group"] = pd.cut(
    comparison["reference_hc_mm_b0"],
    bins=[0, 100, 150, 200, 250, np.inf],
    labels=[
        "<=100 mm",
        "100-150 mm",
        "150-200 mm",
        "200-250 mm",
        ">250 mm"
    ]
)

grouped = comparison.groupby(
    "hc_group",
    observed=True
).agg(
    cases=("filename", "count"),
    b0_mae=("absolute_error_mm_b0", "mean"),
    d2_mae=("absolute_error_mm_d2", "mean"),
    mean_improvement_mm=("error_reduction_mm", "mean"),
    mean_dice_change=("dice_change", "mean")
)

print("\n===== COMPARISON BY HC SIZE =====")
print(grouped.round(3).to_string())

# ==========================================
# 4. MOST IMPROVED AND MOST WORSENED
# ==========================================

columns = [
    "filename",
    "reference_hc_mm_b0",
    "absolute_error_mm_b0",
    "absolute_error_mm_d2",
    "error_reduction_mm",
    "dice_b0",
    "dice_d2"
]

print("\n===== TOP 10 IMPROVED CASES =====")

print(
    comparison.nlargest(
        10, "error_reduction_mm"
    )[columns].round(3).to_string(index=False)
)

print("\n===== TOP 10 WORSENED CASES =====")

print(
    comparison.nsmallest(
        10, "error_reduction_mm"
    )[columns].round(3).to_string(index=False)
)

# ==========================================
# 5. SAVE RESULTS
# ==========================================

comparison.to_csv(
    OUT / "paired_case_comparison.csv",
    index=False
)

grouped.to_csv(
    OUT / "improvement_by_hc_size.csv"
)

comparison.nlargest(
    15, "error_reduction_mm"
).to_csv(
    OUT / "top_15_improvements.csv",
    index=False
)

comparison.nsmallest(
    15, "error_reduction_mm"
).to_csv(
    OUT / "top_15_regressions.csv",
    index=False
)

# ==========================================
# 6. PLOT ERROR CHANGE
# ==========================================

plt.figure(figsize=(8, 6))

plt.scatter(
    comparison.absolute_error_mm_b0,
    comparison.absolute_error_mm_d2,
    alpha=0.7
)

maximum = max(
    comparison.absolute_error_mm_b0.max(),
    comparison.absolute_error_mm_d2.max()
)

plt.plot(
    [0, maximum],
    [0, maximum],
    linestyle="--",
    label="No change"
)

plt.xlabel("B0 HC Error at 0.5 (mm)")
plt.ylabel("D2 HC Error at 0.8 (mm)")
plt.title("Paired HC Error Comparison")
plt.legend()
plt.grid(alpha=0.25)
plt.tight_layout()

plt.savefig(
    OUT / "paired_error_comparison.png",
    dpi=200
)

plt.close()

# ==========================================
# 7. FINAL SAFETY CHECK
# ==========================================

if not comparison[
    ["fit_success_b0", "fit_success_d2"]
].all().all():
    print(
        "WARNING: Some predictions failed; "
        "inspect failure rows before interpreting means."
    )

print("\nReports saved:", OUT)
print("D3 ANALYSIS COMPLETE")
