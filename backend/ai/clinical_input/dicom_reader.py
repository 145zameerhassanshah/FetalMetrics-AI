"""Restricted research DICOM decoder. No anatomical or clinical validation."""
from dataclasses import dataclass
from io import BytesIO
import hashlib
import math
import numpy as np
from PIL import Image
from fastapi import HTTPException
import pydicom

MAX_BYTES = 10 * 1024 * 1024
NATIVE = {'1.2.840.10008.1.2', '1.2.840.10008.1.2.1'}
US_IMAGE = '1.2.840.10008.5.1.4.1.1.6.1'

@dataclass(frozen=True)
class DecodedUltrasound:
    png: bytes
    width: int
    height: int
    source_sha256: str
    calibration: dict | None


def is_dicom(content: bytes) -> bool:
    return len(content) >= 132 and content[128:132] == b'DICM'


def scale_from_regions(ds, width, height):
    """Only a single full-frame, isotropic 2D tissue region in cm is eligible."""
    regions = getattr(ds, 'SequenceOfUltrasoundRegions', [])
    if len(regions) != 1:
        return None
    r = regions[0]
    try:
        if (int(r.RegionSpatialFormat), int(r.RegionDataType), int(r.PhysicalUnitsXDirection), int(r.PhysicalUnitsYDirection)) != (1, 1, 3, 3):
            return None
        if (int(r.RegionLocationMinX0), int(r.RegionLocationMinY0), int(r.RegionLocationMaxX1), int(r.RegionLocationMaxY1)) != (0, 0, width-1, height-1):
            return None
        dx, dy = float(r.PhysicalDeltaX)*10, float(r.PhysicalDeltaY)*10
        if not all(math.isfinite(x) and x > 0 for x in (dx, dy)) or not math.isclose(dx, dy, rel_tol=1e-6, abs_tol=0):
            return None
        return {'pixel_size_mm': dx, 'source': 'DICOM_US_REGION', 'details': {'x_mm_per_pixel': dx, 'y_mm_per_pixel': dy, 'region': [0,0,width-1,height-1], 'units': 'mm', 'scope': 'research_only'}}
    except (AttributeError, ValueError, TypeError, OverflowError):
        return None


def decode_dicom(content: bytes) -> DecodedUltrasound:
    if not content or len(content) > MAX_BYTES:
        raise HTTPException(413 if content else 422, 'DICOM must be nonempty and at most 10 MB.')
    if not is_dicom(content):
        raise HTTPException(415, 'Only DICOM Part 10 files are supported.')
    try:
        ds = pydicom.dcmread(BytesIO(content), force=False)
        if str(ds.file_meta.TransferSyntaxUID) not in NATIVE:
            raise HTTPException(415, 'Compressed or unsupported DICOM transfer syntax.')
        if str(ds.SOPClassUID) != US_IMAGE or str(ds.file_meta.MediaStorageSOPClassUID) != US_IMAGE or str(ds.Modality) != 'US':
            raise HTTPException(415, 'Only single-frame ultrasound image storage is supported.')
        if str(ds.SOPInstanceUID) != str(ds.file_meta.MediaStorageSOPInstanceUID):
            raise HTTPException(422, 'Inconsistent DICOM instance identifiers.')
        if int(getattr(ds, 'NumberOfFrames', 1)) != 1:
            raise HTTPException(415, 'Multi-frame DICOM is not supported.')
        w,h = int(ds.Columns),int(ds.Rows)
        if min(w,h)<64 or max(w,h)>8192 or w*h> min(20_000_000,MAX_BYTES):
            raise HTTPException(422, 'Unsupported DICOM dimensions.')
        if (int(ds.SamplesPerPixel), int(ds.BitsAllocated), int(ds.BitsStored), int(ds.HighBit), int(ds.PixelRepresentation)) != (1,8,8,7,0) or str(ds.PhotometricInterpretation) not in ('MONOCHROME1','MONOCHROME2'):
            raise HTTPException(415, 'Only native unsigned 8-bit grayscale ultrasound is supported.')
        if any(k in ds for k in ('ModalityLUTSequence','VOILUTSequence','PresentationLUTSequence','WindowCenter','WindowWidth','RescaleSlope','RescaleIntercept','PresentationLUTShape','PixelPaddingValue','PixelPaddingRangeLimit')):
            raise HTTPException(415, 'Unsupported pixel transformation metadata.')
        if len(ds.PixelData) != w*h+(w*h%2):
            raise HTTPException(422, 'DICOM pixel data length mismatch.')
        arr = ds.pixel_array
        if arr.shape != (h,w) or arr.dtype != np.uint8:
            raise HTTPException(422, 'Unexpected DICOM pixel layout.')
        if ds.PhotometricInterpretation == 'MONOCHROME1':
            arr = 255-arr
        stream = BytesIO()
        Image.fromarray(arr).save(stream,format='PNG')
        png=stream.getvalue()
        if len(png)>MAX_BYTES:
            raise HTTPException(413,'Decoded image exceeds the supported size.')
        return DecodedUltrasound(png,w,h,hashlib.sha256(content).hexdigest(),scale_from_regions(ds,w,h))
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(422,'Invalid or unsupported DICOM image.') from exc
