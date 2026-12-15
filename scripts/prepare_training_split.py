
from pathlib import Path

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

# =====================================
# CONFIGURATION
# =====================================

INPUT = Path(
    "outputs/dataset_splits/dataset_manifest.csv"
)

OUTPUT = Path("outputs/dataset_splits")
OUTPUT.mkdir(parents=True, exist_ok=True)

SEED = 42

# =====================================
# LOAD VERIFIED MANIFEST
# =====================================

df = pd.read_csv(
    INPUT,
    dtype={"subject_group": str}
)

required = [
    "filename",
    "split",
    "subject_group",
    "image_sha256"
]

if not set(required).issubset(df.columns):
    raise ValueError("Manifest missing required columns")

assert len(df) == 999
assert df["filename"].is_unique

development = df[
    df["split"] == "development"
].copy()

holdout = df[
    df["split"] == "holdout"
].copy()

assert len(development) == 737
assert len(holdout) == 262

# =====================================
# SPLIT 1: TRAIN VS REMAINING
# =====================================

splitter1 = GroupShuffleSplit(
    n_splits=1,
    test_size=0.20,
    random_state=SEED
)

train_idx, remaining_idx = next(
    splitter1.split(
        development,
        groups=development["subject_group"]
    )
)

train = development.iloc[train_idx].copy()
remaining = development.iloc[remaining_idx].copy()

# =====================================
# SPLIT 2: VALIDATION VS CALIBRATION
# =====================================

splitter2 = GroupShuffleSplit(
    n_splits=1,
    test_size=0.50,
    random_state=SEED
)

val_idx, cal_idx = next(
    splitter2.split(
        remaining,
        groups=remaining["subject_group"]
    )
)

validation = remaining.iloc[val_idx].copy()
calibration = remaining.iloc[cal_idx].copy()

train["final_split"] = "train"
validation["final_split"] = "validation"
calibration["final_split"] = "calibration"
holdout["final_split"] = "holdout"

# =====================================
# COMBINE AND VERIFY
# =====================================

final = pd.concat(
    [train, validation, calibration, holdout],
    ignore_index=True
)

assert len(final) == 999
assert final["filename"].is_unique
assert final["final_split"].notna().all()

splits = [
    "train",
    "validation",
    "calibration",
    "holdout"
]

for i, a in enumerate(splits):
    for b in splits[i + 1:]:
        subset_a = final[
            final["final_split"] == a
        ]
        subset_b = final[
            final["final_split"] == b
        ]

        groups_a = set(
            subset_a["subject_group"]
        )
        groups_b = set(
            subset_b["subject_group"]
        )

        hashes_a = set(
            subset_a["image_sha256"]
        )
        hashes_b = set(
            subset_b["image_sha256"]
        )

        assert not groups_a & groups_b, (
            f"Subject-group leakage: {a} vs {b}"
        )

        assert not hashes_a & hashes_b, (
            f"Image duplicate leakage: {a} vs {b}"
        )

# =====================================
# HANDLE EXACT DUPLICATES
# =====================================

final["use_for_training"] = (
    final["final_split"] == "train"
)

# Keep only one copy per hash during training.
duplicate_train = final[
    final["final_split"] == "train"
].duplicated(
    subset="image_sha256",
    keep="first"
)

final.loc[
    duplicate_train.index[duplicate_train],
    "use_for_training"
] = False

# =====================================
# EXPORT
# =====================================

output_path = (
    OUTPUT / "final_training_manifest.csv"
)

final.to_csv(
    output_path,
    index=False
)

print("\n===== FINAL DATASET SPLITS =====")

print(
    final["final_split"]
    .value_counts()
    .reindex(splits)
    .to_string()
)

print("\nTraining cases after deduplication:",
      int(final["use_for_training"].sum()))

print("Total records:", len(final))
print("Cross-split group overlap: 0")
print("Cross-split hash overlap: 0")

print("\nSaved:", output_path)
print("SPLIT PREPARATION SUCCESSFUL")
