import base64
import cv2
import numpy as np
import torch
from fastapi import HTTPException, UploadFile
from backend.ai.config import MAX_UPLOAD_BYTES, MAX_IMAGE_PIXELS, MODEL_CODE, PREDICTION_THRESHOLD
from backend.ai.model_registry import model_state
from backend.ai.image_validation import validate_image_dimensions
from backend.ai.geometry.ellipse import calculate_perimeter, largest_ellipse
from backend.ai.quality import technical_quality
from backend.ai.reliability import reference_band
from backend.ai.stability import reflection_check

async def run_inference(
    file: UploadFile,
    pixel_size_mm: float,
):

    if (
        not np.isfinite(pixel_size_mm)
        or pixel_size_mm <= 0
    ):
        raise HTTPException(
            status_code=422,
            detail=(
                "A positive valid mm/pixel "
                "calibration is required."
            ),
        )

    if file.content_type not in {
        "image/png",
        "image/jpeg",
    }:
        raise HTTPException(
            status_code=415,
            detail=(
                "Only PNG and JPEG images "
                "are supported."
            ),
        )

    contents = await file.read(
        MAX_UPLOAD_BYTES + 1
    )

    if not contents:
        raise HTTPException(
            status_code=422,
            detail="Image is empty.",
        )

    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Maximum upload size is 10 MB.",
        )

    validate_image_dimensions(contents)

    image = cv2.imdecode(
        np.frombuffer(
            contents,
            dtype=np.uint8,
        ),
        cv2.IMREAD_GRAYSCALE,
    )

    if image is None:
        raise HTTPException(
            status_code=422,
            detail="Image decoding failed.",
        )

    height, width = image.shape

    if (
        min(height, width) < 32
        or height * width > MAX_IMAGE_PIXELS
    ):
        raise HTTPException(
            status_code=422,
            detail="Unsupported image dimensions.",
        )

    if "model" not in model_state:
        raise HTTPException(
            status_code=503,
            detail="AI model is not loaded.",
        )

    image_size = model_state["image_size"]

    if model_state.get("architecture") == "CSM":
        from research.evaluation.csm_predict import predict
        mask = predict(model_state["model"], image, model_state["preserve_aspect"])
    else:
        resized = cv2.resize(
            image,
            (image_size, image_size),
            interpolation=cv2.INTER_AREA,
        )

        tensor = torch.from_numpy(
            resized.astype(np.float32) / 255.0
        )[None, None]

        with torch.inference_mode():

            logits = model_state["model"](
                tensor
            )

            probability = torch.sigmoid(
                logits
            )[0, 0].numpy()

        small_mask = (
            probability > PREDICTION_THRESHOLD
        ).astype(np.uint8)

        mask = cv2.resize(
            small_mask,
            (width, height),
            interpolation=cv2.INTER_NEAREST,
        )

    dual = None
    if model_state.get('code') == 'CSM-DUAL':
        from backend.ai.dual_check import assess
        try:
            dual, _, _, dual_repeat = assess(image, pixel_size_mm, model_state, model_state['secondary'], mask)
        except (RuntimeError, ValueError, cv2.error, MemoryError):
            dual = {'policy':'dual_screen_v1','status':'withheld','difference_mm':None,'mask_overlap':None,'reasons':['Cross-check could not be completed']}
        if dual['status'] == 'withheld':
            return {'status':'measurement_failed','model':'CSM-DUAL','checkpoint_sha256':model_state['checkpoint_sha256'],
                    'checkpoint_epoch':model_state['epoch'],'hc_mm':None,'pixel_size_mm':pixel_size_mm,
                    'image_width':width,'image_height':height,'threshold':PREDICTION_THRESHOLD,'overlay_base64':None,
                    'review_required':True,'reliability_assessed':False,'clinical_use':False,'reference_error_band':None,
                    'technical_quality':{'status':'check_required','flags':dual['reasons'],'dual_check':dual},
                    'message':'Automatic measurement withheld. Independent measurement required.'}

    ellipse = largest_ellipse(mask)

    if ellipse is None or not np.isfinite([*ellipse[0], *ellipse[1], ellipse[2]]).all() or min(ellipse[1]) <= 0:

        return {
            "status": "measurement_failed",
            "model": model_state.get("code", MODEL_CODE),
            "checkpoint_sha256": model_state.get("checkpoint_sha256"),
            "checkpoint_epoch": model_state["epoch"],
            "hc_mm": None,
            "pixel_size_mm": pixel_size_mm,
            "image_width": width,
            "image_height": height,
            "threshold": PREDICTION_THRESHOLD,
            "overlay_base64": None,
            "review_required": True,
            "reliability_assessed": False,
            "technical_quality": technical_quality(image, mask, None),
            "reference_error_band": None,
            "clinical_use": False,
            "message": (
                "No valid ellipse was detected. "
                "Use an independent measurement or another suitable scan."
            ),
        }

    hc_mm = calculate_perimeter(
        ellipse,
        pixel_size_mm,
    )

    quality = technical_quality(image, mask, ellipse)
    if dual is not None:
        quality['dual_check'] = dual
        quality['reflection_check'] = dual_repeat
    elif model_state.get("architecture") == "CSM":
        try:
            quality["reflection_check"] = reflection_check(
                image, hc_mm, pixel_size_mm,
                lambda img: predict(model_state["model"], img, model_state["preserve_aspect"]),
            )
        except (RuntimeError, ValueError, cv2.error):
            quality["reflection_check"] = {"status": "unavailable", "difference_mm": None}
        if quality["reflection_check"]["status"] != "measured":
            quality["flags"].append("Repeat prediction did not yield a measurable outline")
            quality["status"] = "check_required"

    overlay = cv2.cvtColor(
        image,
        cv2.COLOR_GRAY2BGR,
    )

    cv2.ellipse(
        overlay,
        ellipse,
        (0, 0, 255),
        2,
    )

    encoded_ok, encoded = cv2.imencode(
        ".png",
        overlay,
    )

    if not encoded_ok:
        raise HTTPException(
            status_code=500,
            detail="Overlay encoding failed.",
        )

    overlay_base64 = base64.b64encode(
        encoded.tobytes()
    ).decode("ascii")

    return {
        "status": "experimental_result",
        "model": model_state.get("code", MODEL_CODE),
        "checkpoint_sha256": model_state.get("checkpoint_sha256"),
        "checkpoint_epoch": model_state["epoch"],
        "hc_mm": round(hc_mm, 3),
        "pixel_size_mm": pixel_size_mm,
        "image_width": width,
        "image_height": height,
        "threshold": PREDICTION_THRESHOLD,
        "overlay_base64": overlay_base64,
        "review_required": True,
        "reliability_assessed": False,
        "technical_quality": quality,
        "reference_error_band": None if dual is not None else reference_band(contents, pixel_size_mm, model_state),
        "clinical_use": False,
        "warning": (
            "Research-only experimental measurement. "
            "Prediction reliability has not been "
            "evaluated for this image. "
            "Not for clinical decisions."
        ),
    }
