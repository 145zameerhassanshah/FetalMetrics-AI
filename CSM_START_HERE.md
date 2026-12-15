# FetalMetrics CSM research upgrade
Merge this patch into the existing Integrated Workspace Upgrade (ab92f134c801). Stop servers while training. No migration, dependency install, dataset download, or checkpoint replacement is required. Preserve .venv, data, outputs, frontend/node_modules, and external/CSM. The patch includes the previously reported landing page prerender correction. It does not fix Windows memory exhaustion.

From the project root in the existing virtual environment:

1. `python -m unittest discover -s backend/tests -p test_csm.py -v`
2. `python -m scripts.prepare_enhanced_hc18`
3. `python -u -m scripts.train_csm --variant base --smoke`
4. `python -u -m scripts.train_csm --variant base --epochs 10`
5. `python -m scripts.evaluate_csm --checkpoint outputs/csm_base/best_csm.pt --split validation`
6. `python -u -m scripts.train_csm --variant enhanced --epochs 10`
7. `python -m scripts.evaluate_csm --checkpoint outputs/csm_enhanced/best_csm.pt --split validation`

Optional isolated aspect-ratio experiment: `python -u -m scripts.train_csm --variant geo --epochs 10` and evaluate its checkpoint with the same command, changing the path to outputs/csm_geo/best_csm.pt. Output folders must not already exist; use --out with a fresh directory on rerun. Smoke checkpoints cannot be evaluated by the official evaluator. The smoke run is only a four-case training/two-case validation pipeline check. Full runs use 587 deduplicated training images and 79 validation images. Calibration and holdout remain excluded from training and selection. Existing manifest validation verifies image hashes and group/split integrity; it does not establish clinical provenance. Derived annotations are only for development cases and are not independent clinical landmarks. No image copies are created. Base is an adapted CSM baseline, not an exact reproduction of the original preprocessing/augmentation protocol. Enhanced changes multiple factors; an ablation is necessary to attribute improvements. The area loss is a geometric surrogate, not a differentiable HC loss. The supplied CSM architecture is retained from user-provided original source; upstream attribution and license apply: https://github.com/ApeMocker/CSM-for-fetal-HC-measurement .

Actual training data and B1 weights are not present in this archive. CPU synthetic tests passed in the build environment (PyTorch 2.10); actual training, accuracy, validation, calibration, holdout, and Windows compatibility still need verification. No 97% result is claimed. The active clinical application still uses B1; do not replace its checkpoint with a CSM file. Runtime model registry, reliability calibration, additional datasets, and remaining workstation/enterprise modules are not implemented by this patch. Do not use these models for clinical decisions.
