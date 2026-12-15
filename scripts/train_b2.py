
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from research.models.small_unet import SmallUNet
import os
import random
import time
import json

import cv2
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader, WeightedRandomSampler
from research.evaluation.checkpoint_evaluation import checked_manifest

ROOT = Path(__file__).resolve().parents[1]

MANIFEST = ROOT / (
    "outputs/dataset_splits/final_training_manifest.csv"
)

OUT = ROOT / "outputs/unet_b2"
OUT.mkdir(parents=True, exist_ok=False)

SEED = 42
IMAGE_SIZE = 192
BATCH_SIZE = 4
MAX_EPOCHS = 35
PATIENCE = 8
LR = 0.001
DEVICE = torch.device("cpu")

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
torch.set_num_threads(
    max(1, min(2, os.cpu_count() or 1))
)

random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)


def resolve(value):
    p = Path(str(value))
    return p if p.is_absolute() else ROOT / p


# =====================================
# DATASET
# =====================================

class HC18Dataset(Dataset):

    def __init__(self, dataframe):
        self.df = dataframe.reset_index(drop=True)

    def __len__(self):
        return len(self.df)

    def __getitem__(self, index):

        row = self.df.iloc[index]

        image = cv2.imread(
            str(resolve(row["image_path"])),
            cv2.IMREAD_GRAYSCALE
        )

        annotation = cv2.imread(
            str(resolve(row["annotation_path"])),
            cv2.IMREAD_GRAYSCALE
        )

        if image is None or annotation is None:
            raise ValueError(
                f"Cannot read {row['filename']}"
            )

        if image.shape != annotation.shape:
            raise ValueError("Image/annotation mismatch")

        y, x = np.where(annotation > 0)

        if len(x) < 5:
            raise ValueError("Invalid annotation")

        pts = np.column_stack(
            [x, y]
        ).astype(np.float32)

        ellipse = cv2.fitEllipse(
            pts.reshape(-1, 1, 2)
        )

        mask = np.zeros_like(annotation)

        cv2.ellipse(mask, ellipse, 255, -1)

        image = cv2.resize(
            image,
            (IMAGE_SIZE, IMAGE_SIZE),
            interpolation=cv2.INTER_AREA
        )

        mask = cv2.resize(
            mask,
            (IMAGE_SIZE, IMAGE_SIZE),
            interpolation=cv2.INTER_NEAREST
        )

        image = torch.from_numpy(
            image.astype(np.float32) / 255.0
        ).unsqueeze(0)

        mask = torch.from_numpy(
            (mask > 127).astype(np.float32)
        ).unsqueeze(0)

        return image, mask


# =====================================
# IDENTICAL B0 ARCHITECTURE
# =====================================




# =====================================
# LOSS / METRIC
# =====================================

def combined_loss(logits, targets):

    bce = F.binary_cross_entropy_with_logits(
        logits, targets
    )

    probs = torch.sigmoid(logits)

    intersection = (
        probs * targets
    ).sum(dim=(1, 2, 3))

    denominator = (
        probs.sum(dim=(1, 2, 3))
        + targets.sum(dim=(1, 2, 3))
    )

    dice_loss = 1 - (
        (2 * intersection + 1e-6)
        / (denominator + 1e-6)
    ).mean()

    return bce + dice_loss


def dice_per_image(logits, targets):

    pred = (
        torch.sigmoid(logits) > 0.5
    ).float()

    intersection = (
        pred * targets
    ).sum(dim=(1, 2, 3))

    denominator = (
        pred.sum(dim=(1, 2, 3))
        + targets.sum(dim=(1, 2, 3))
    )

    return (
        (2 * intersection + 1e-6)
        / (denominator + 1e-6)
    )


# =====================================
# READ VERIFIED SPLITS
# =====================================

df = checked_manifest(MANIFEST)

train = df[
    (df.final_split == "train")
    & (
        df.use_for_training.astype(str)
        .str.lower() == "true"
    )
].copy()

validation = df[
    df.final_split == "validation"
].copy()

assert len(train) == 587
assert len(validation) == 79

generator = torch.Generator()
generator.manual_seed(SEED)

groups = pd.cut(train["head circumference (mm)"], bins=[0,100,200,300,float("inf")], right=False, labels=False)
if groups.isna().any(): raise ValueError("Invalid HC reference")
counts = groups.value_counts()
weights = torch.tensor([1.0 / counts[g] for g in groups], dtype=torch.double)
sampler = WeightedRandomSampler(weights, len(train), replacement=True, generator=generator)
train_loader = DataLoader(
    HC18Dataset(train),
    batch_size=BATCH_SIZE,
    sampler=sampler,
    num_workers=0,
    generator=generator
)

val_loader = DataLoader(
    HC18Dataset(validation),
    batch_size=BATCH_SIZE,
    shuffle=False,
    num_workers=0
)


# =====================================
# MODEL AND OPTIMIZER
# =====================================

model = SmallUNet().to(DEVICE)

optimizer = torch.optim.Adam(
    model.parameters(),
    lr=LR
)

config = {
    "experiment": "B2",
    "architecture": "SmallUNet",
    "seed": SEED,
    "image_size": IMAGE_SIZE,
    "batch_size": BATCH_SIZE,
    "maximum_epochs": MAX_EPOCHS,
    "early_stopping_patience": PATIENCE,
    "learning_rate": LR,
    "training_cases": len(train),
    "validation_cases": len(validation),
    "checkpoint_selection": "validation_dice",
    "sampling": "inverse_frequency_HC_bins_100_200_300_mm",
    "size_bin_counts": {str(k): int(v) for k,v in counts.items()},
    "model_parameters": sum(
        p.numel() for p in model.parameters()
    )
}

(OUT / "config.json").write_text(
    json.dumps(config, indent=2),
    encoding="utf-8"
)

print("\n===== B2 TRAINING =====")
print("Device:", DEVICE)
print("Training cases:", len(train))
print("Validation cases:", len(validation))
print("Model parameters:", config["model_parameters"])
print("Maximum epochs:", MAX_EPOCHS)
print("Early stopping patience:", PATIENCE)
print("Calibration / holdout excluded.")

best_dice = -1.0
best_epoch = 0
epochs_without_improvement = 0

history = []
start_time = time.perf_counter()


# =====================================
# TRAIN AND VALIDATE
# =====================================

for epoch in range(1, MAX_EPOCHS + 1):

    model.train()

    train_loss_total = 0.0
    train_count = 0

    for images, masks in train_loader:

        images = images.to(DEVICE)
        masks = masks.to(DEVICE)

        optimizer.zero_grad()

        logits = model(images)
        loss = combined_loss(logits, masks)

        loss.backward()
        optimizer.step()

        n = images.size(0)

        train_loss_total += loss.item() * n
        train_count += n

    train_loss = train_loss_total / train_count

    model.eval()

    val_loss_total = 0.0
    dice_sum = 0.0
    val_count = 0

    with torch.inference_mode():

        for images, masks in val_loader:

            images = images.to(DEVICE)
            masks = masks.to(DEVICE)

            logits = model(images)
            loss = combined_loss(logits, masks)

            scores = dice_per_image(
                logits, masks
            )

            n = images.size(0)

            val_loss_total += loss.item() * n
            dice_sum += scores.sum().item()
            val_count += n

    val_loss = val_loss_total / val_count
    val_dice = dice_sum / val_count

    history.append({
        "epoch": epoch,
        "train_loss": train_loss,
        "val_loss": val_loss,
        "val_dice": val_dice
    })

    improved = val_dice > best_dice + 1e-5

    if improved:

        best_dice = val_dice
        best_epoch = epoch
        epochs_without_improvement = 0

        torch.save({
            "model_state_dict": model.state_dict(),
            "epoch": epoch,
            "validation_dice": val_dice,
            "image_size": IMAGE_SIZE,
            "seed": SEED,
            "experiment": "B2"
        }, OUT / "best_unet.pt")

    else:
        epochs_without_improvement += 1

    pd.DataFrame(history).to_csv(
        OUT / "training_history.csv",
        index=False
    )

    print(
        f"Epoch {epoch:02d}/{MAX_EPOCHS} | "
        f"Train Loss: {train_loss:.4f} | "
        f"Val Loss: {val_loss:.4f} | "
        f"Val Dice: {val_dice:.4f} | "
        f"Best: {best_dice:.4f}",
        flush=True
    )

    if epochs_without_improvement >= PATIENCE:
        print("Early stopping triggered.")
        break


# =====================================
# FINAL EXPERIMENT REPORT
# =====================================

duration = time.perf_counter() - start_time

summary = {
    "experiment": "B2",
    "epochs_completed": len(history),
    "best_epoch": best_epoch,
    "best_validation_dice": best_dice,
    "training_duration_seconds": duration
}

(OUT / "training_summary.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("\n===== B2 COMPLETE =====")
print("Best epoch:", best_epoch)
print("Best validation Dice:", round(best_dice, 4))
print("Elapsed seconds:", round(duration, 1))
print("Checkpoint:", OUT / "best_unet.pt")
print("History:", OUT / "training_history.csv")
print("B0 and B1 unchanged.")
