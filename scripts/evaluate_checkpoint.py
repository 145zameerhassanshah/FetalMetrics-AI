"""Evaluate frozen B1 on validation or held-out HC18 records; writes fresh metrics only."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import torch
from backend.config.app import ROOT_DIR
from backend.ai.config import CHECKPOINT
from research.evaluation.checkpoint_evaluation import evaluate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--split', choices=['validation', 'calibration', 'holdout'], required=True)
    parser.add_argument("--checkpoint", type=Path, default=CHECKPOINT)
    args = parser.parse_args()
    torch.set_num_threads(2)
    manifest = ROOT_DIR / 'outputs/dataset_splits/final_training_manifest.csv'
    output = ROOT_DIR / 'outputs' / 'frozen_evaluation' / (args.split + '_' + datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f'))
    evaluate(manifest, args.split, output, checkpoint=args.checkpoint.resolve())
    print('Results:', output)


if __name__ == '__main__':
    main()
