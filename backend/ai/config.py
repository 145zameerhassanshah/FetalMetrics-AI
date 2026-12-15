from backend.config.app import ROOT_DIR

CHECKPOINT = ROOT_DIR / "outputs/unet_b1/best_unet.pt"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 25_000_000
MODEL_CODE = "B1"
PREDICTION_THRESHOLD = 0.5
