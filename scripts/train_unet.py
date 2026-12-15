
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from research.models.small_unet import SmallUNet
import os
import random

import cv2
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader


# ==========================================
# 1. CONFIGURATION
# ==========================================

SEED = 42
IMAGE_SIZE = 192
BATCH_SIZE = 4
EPOCHS = 12
LEARNING_RATE = 0.001

MANIFEST = Path(
    "outputs/dataset_splits/final_training_manifest.csv"
)

OUT = Path("outputs/unet_baseline")
OUT.mkdir(parents=True, exist_ok=True)

DEVICE = torch.device("cpu")

torch.set_num_threads(
    max(1, min(4, os.cpu_count() or 1))
)

random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)

print("Device:", DEVICE)
print("PyTorch:", torch.__version__)


# ==========================================
# 2. DATASET LOADER
# ==========================================

class HC18Dataset(Dataset):

    def __init__(self, dataframe):
        self.df = dataframe.reset_index(drop=True)

    def __len__(self):
        return len(self.df)

    def __getitem__(self, index):

        row = self.df.iloc[index]

        image = cv2.imread(
            str(row["image_path"]),
            cv2.IMREAD_GRAYSCALE
        )

        annotation = cv2.imread(
            str(row["annotation_path"]),
            cv2.IMREAD_GRAYSCALE
        )

        if image is None or annotation is None:
            raise ValueError(
                f"Unreadable: {row['filename']}"
            )

        if image.shape != annotation.shape:
            raise ValueError("Image-mask mismatch")

        # Fit expert ellipse outline.
        y, x = np.where(annotation > 0)

        if len(x) < 5:
            raise ValueError("Invalid annotation")

        points = np.column_stack(
            (x, y)
        ).astype(np.float32)

        ellipse = cv2.fitEllipse(
            points.reshape(-1, 1, 2)
        )

        mask = np.zeros_like(annotation)

        cv2.ellipse(
            mask, ellipse, 255, -1
        )

        # Resize both to identical input dimensions.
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

        image = (
            image.astype(np.float32) / 255.0
        )

        mask = (
            mask > 127
        ).astype(np.float32)

        image = torch.from_numpy(
            image.copy()
        ).unsqueeze(0)

        mask = torch.from_numpy(
            mask.copy()
        ).unsqueeze(0)

        return image, mask


# ==========================================
# 3. LIGHTWEIGHT U-NET
# ==========================================




# ==========================================
# 4. LOSS AND DICE METRIC
# ==========================================

def dice_score(logits, targets):

    predictions = (
        torch.sigmoid(logits) > 0.5
    ).float()

    intersection = (
        predictions * targets
    ).sum(dim=(1, 2, 3))

    denominator = (
        predictions.sum(dim=(1, 2, 3))
        + targets.sum(dim=(1, 2, 3))
    )

    return (
        (2 * intersection + 1e-6)
        / (denominator + 1e-6)
    ).mean()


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


# ==========================================
# 5. LOAD VERIFIED SPLITS
# ==========================================

df = pd.read_csv(MANIFEST)

required = {
    "final_split",
    "use_for_training",
    "image_path",
    "annotation_path"
}

if not required.issubset(df.columns):
    raise ValueError("Missing manifest columns")

train_df = df[
    (df["final_split"] == "train")
    & (
        df["use_for_training"]
        .astype(str).str.lower() == "true"
    )
].copy()

val_df = df[
    df["final_split"] == "validation"
].copy()

assert len(train_df) == 587, (
    f"Expected 587 training cases; got {len(train_df)}"
)

assert len(val_df) == 79, (
    f"Expected 79 validation cases; got {len(val_df)}"
)

train_loader = DataLoader(
    HC18Dataset(train_df),
    batch_size=BATCH_SIZE,
    shuffle=True,
    num_workers=0
)

val_loader = DataLoader(
    HC18Dataset(val_df),
    batch_size=BATCH_SIZE,
    shuffle=False,
    num_workers=0
)

print("Training cases:", len(train_df))
print("Validation cases:", len(val_df))
print("Calibration and holdout excluded.")


# ==========================================
# 6. INITIALIZE MODEL
# ==========================================

model = SmallUNet().to(DEVICE)

optimizer = torch.optim.Adam(
    model.parameters(),
    lr=LEARNING_RATE
)

parameter_count = sum(
    p.numel() for p in model.parameters()
)

print("Model parameters:", parameter_count)


# ==========================================
# 7. TRAINING LOOP
# ==========================================

best_val_dice = -1.0
history = []

for epoch in range(1, EPOCHS + 1):

    model.train()

    train_loss_sum = 0.0
    train_count = 0

    for images, masks in train_loader:

        images = images.to(DEVICE)
        masks = masks.to(DEVICE)

        optimizer.zero_grad()

        logits = model(images)

        loss = combined_loss(
            logits, masks
        )

        loss.backward()

        optimizer.step()

        n = images.size(0)
        train_loss_sum += loss.item() * n
        train_count += n

    train_loss = (
        train_loss_sum / train_count
    )

    # --------------------------------------
    # VALIDATION
    # --------------------------------------

    model.eval()

    val_dice_sum = 0.0
    val_loss_sum = 0.0
    val_count = 0

    with torch.no_grad():

        for images, masks in val_loader:

            images = images.to(DEVICE)
            masks = masks.to(DEVICE)

            logits = model(images)

            loss = combined_loss(
                logits, masks
            )

            dice = dice_score(
                logits, masks
            )

            n = images.size(0)

            val_loss_sum += loss.item() * n
            val_dice_sum += dice.item() * n
            val_count += n

    val_loss = val_loss_sum / val_count
    val_dice = val_dice_sum / val_count

    history.append({
        "epoch": epoch,
        "train_loss": train_loss,
        "val_loss": val_loss,
        "val_dice": val_dice
    })

    print(
        f"Epoch {epoch:02d}/{EPOCHS} | "
        f"Train Loss: {train_loss:.4f} | "
        f"Val Loss: {val_loss:.4f} | "
        f"Val Dice: {val_dice:.4f}",
        flush=True
    )

    # --------------------------------------
    # SAVE BEST MODEL
    # --------------------------------------

    if val_dice > best_val_dice:

        best_val_dice = val_dice

        torch.save({
            "model_state_dict": model.state_dict(),
            "epoch": epoch,
            "validation_dice": val_dice,
            "image_size": IMAGE_SIZE,
            "seed": SEED
        }, OUT / "best_unet.pt")

        print("  Best checkpoint saved.")


# ==========================================
# 8. SAVE RESULTS
# ==========================================

pd.DataFrame(history).to_csv(
    OUT / "training_history.csv",
    index=False
)

print("\n===================================")
print("U-NET BASELINE TRAINING COMPLETED")
print("===================================")

print("Best validation Dice:",
      round(best_val_dice, 4))

print("Model:", OUT / "best_unet.pt")
print("History:", OUT / "training_history.csv")
print("Original HC18 dataset unchanged.")
