
from pathlib import Path
import pandas as pd

BASE = Path("data/raw")
TRAIN = BASE / "training_set"
TEST = BASE / "test_set"

train_images = sorted(
    p for p in TRAIN.rglob("*.png")
    if not p.stem.endswith("_Annotation")
)

annotations = sorted(
    p for p in TRAIN.rglob("*.png")
    if p.stem.endswith("_Annotation")
)

test_images = sorted(TEST.rglob("*.png"))

train_csv = pd.read_csv(
    BASE / "training_set_pixel_size_and_HC.csv"
)

test_csv = pd.read_csv(
    BASE / "test_set_pixel_size.csv"
)

missing_annotations = [
    str(img.relative_to(TRAIN))
    for img in train_images
    if not img.with_name(
        img.stem + "_Annotation.png"
    ).exists()
]

missing_images = [
    str(ann.relative_to(TRAIN))
    for ann in annotations
    if not ann.with_name(
        ann.name.replace("_Annotation.png", ".png")
    ).exists()
]

image_names = {p.name for p in train_images}
test_names = {p.name for p in test_images}

missing_train_csv_images = (
    set(train_csv["filename"]) - image_names
)

missing_test_csv_images = (
    set(test_csv["filename"]) - test_names
)

print("\n===== HC18 DATASET VERIFICATION =====")

print("Training images:", len(train_images))
print("Training annotations:", len(annotations))
print("Test images:", len(test_images))
print("Training CSV rows:", len(train_csv))
print("Test CSV rows:", len(test_csv))

print("Missing annotations:", len(missing_annotations))
print("Missing training images:", len(missing_images))
print("CSV training mismatches:", len(missing_train_csv_images))
print("CSV test mismatches:", len(missing_test_csv_images))

assert len(train_images) == 999
assert len(annotations) == 999
assert len(test_images) == 335

assert len(train_csv) == 999
assert len(test_csv) == 335

assert not missing_annotations
assert not missing_images
assert not missing_train_csv_images
assert not missing_test_csv_images

print("\nSUCCESS: HC18 dataset structure verified!")
