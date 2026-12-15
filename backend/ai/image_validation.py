import struct
from fastapi import HTTPException
from .config import MAX_IMAGE_PIXELS

def validate_image_dimensions(contents):

    # PNG dimensions can be checked before decoding.
    if contents.startswith(b"\x89PNG\r\n\x1a\n"):

        if len(contents) < 24:
            raise HTTPException(
                status_code=422,
                detail="Invalid PNG image.",
            )

        width, height = struct.unpack(
            ">II",
            contents[16:24],
        )

        if (
            width <= 0
            or height <= 0
            or width * height > MAX_IMAGE_PIXELS
        ):
            raise HTTPException(
                status_code=413,
                detail=(
                    "Image dimensions exceed "
                    "the supported limit."
                ),
            )
