
from pathlib import Path
import hashlib
import re

import pandas as pd

ROOT = Path("data")
RAW = ROOT / "raw"
SPLITS = ROOT / "splits"
OUTPUT = Path("outputs/dataset_splits")
OUTPUT.mkdir(parents=True, exist_ok=True)

HC_CSV = RAW / "training_set_pixel_size_and_HC.csv"
TRAIN_CSV = SPLITS / "Head_Train.csv"
TEST_CSV = SPLITS / "Head_Test.csv"

IMAGE_DIR = RAW / "training_set"

def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)
    return h.hexdigest()

def group_from_name(name):
    match = re.fullmatch(
        r"(\d+)_(?:\d+)?HC\.png", name
    )
    if match is None:
        raise ValueError(
            f"Unexpected HC18 filename: {name}"
        )
    return match.group(1)

# Load the official HC18 reference
hc = pd.read_csv(HC_CSV)
hc["filename"] = hc["filename"].astype(str).str.strip()

if hc["filename"].duplicated().any():
    raise ValueError("Duplicate filenames in HC18 CSV")

# Load published split metadata
train = pd.read_csv(TRAIN_CSV)
test = pd.read_csv(TEST_CSV)

for name, frame in [("train", train), ("test", test)]:
    if "image_name" not in frame.columns:
        raise ValueError(
            f"Missing image_name column in {name}"
        )

    frame["image_name"] = (
        frame["image_name"].astype(str).str.strip()
    )

    if frame["image_name"].duplicated().any():
        raise ValueError(
            f"Duplicate assignments in {name}"
        )

train_names = set(train["image_name"])
test_names = set(test["image_name"])
hc_names = set(hc["filename"])

print("\n===== PUBLISHED SPLIT VERIFICATION =====")
print("Development records:", len(train))
print("Held-out records:", len(test))

assert len(train) == 737
assert len(test) == 262

assert not train_names.intersection(test_names), (
    "Same filename assigned to both splits"
)

assert train_names.union(test_names) == hc_names, (
    "Published split and local HC18 filenames differ"
)

# Verify subject grouping from filename convention
train_groups = {
    group_from_name(x) for x in train_names
}
test_groups = {
    group_from_name(x) for x in test_names
}

group_overlap = train_groups & test_groups

if group_overlap:
    raise ValueError(
        f"Subject-group leakage: {sorted(group_overlap)}"
    )

# Find all original training images recursively
paths = {}

for path in IMAGE_DIR.rglob("*.png"):
    if path.stem.endswith("_Annotation"):
        continue

    if path.name in paths:
        raise ValueError(
            f"Duplicate local filename: {path.name}"
        )

    paths[path.name] = path

if set(paths) != hc_names:
    raise ValueError(
        "Local PNGs and HC18 CSV do not match"
    )

# Construct one manifest row per original case
manifest = hc.copy()

manifest["split"] = manifest["filename"].map(
    lambda x: (
        "development" if x in train_names
        else "holdout"
    )
)

manifest["subject_group"] = (
    manifest["filename"].map(group_from_name)
)

manifest["image_path"] = (
    manifest["filename"].map(
        lambda x: str(paths[x])
    )
)

manifest["annotation_path"] = (
    manifest["filename"].map(
        lambda x: str(
            paths[x].with_name(
                paths[x].stem + "_Annotation.png"
            )
        )
    )
)

manifest["image_sha256"] = (
    manifest["filename"].map(
        lambda x: sha256(paths[x])
    )
)

# Detect exact duplicate content crossing splits
hash_groups = manifest.groupby("image_sha256")

cross_split_hashes = []

for hash_value, group in hash_groups:
    if group["split"].nunique() > 1:
        cross_split_hashes.append(hash_value)

if cross_split_hashes:
    raise ValueError(
        f"Exact duplicate leakage across splits: "
        f"{len(cross_split_hashes)}"
    )

manifest["duplicate_image"] = (
    manifest.duplicated(
        "image_sha256", keep=False
    )
)

# Prevent incomplete manifests from being saved
assert len(manifest) == 999
assert manifest["filename"].is_unique
assert manifest["split"].value_counts().to_dict() == {
    "development": 737,
    "holdout": 262
}

output_path = OUTPUT / "dataset_manifest.csv"

manifest.sort_values(
    ["split", "subject_group", "filename"]
).to_csv(output_path, index=False)

print("\n===== VERIFIED RESULTS =====")
print("Total cases:", len(manifest))
print("Development cases:",
      sum(manifest["split"] == "development"))
print("Holdout cases:",
      sum(manifest["split"] == "holdout"))
print("Development subject groups:",
      len(train_groups))
print("Holdout subject groups:",
      len(test_groups))
print("Cross-split group overlap:", len(group_overlap))
print("Cross-split exact duplicate hashes:",
      len(cross_split_hashes))
print("Rows in duplicate-image groups:",
      int(manifest["duplicate_image"].sum()))

print("\nManifest saved:", output_path)
print("Original files unchanged.")
print("SPLIT VERIFICATION SUCCESSFUL")
