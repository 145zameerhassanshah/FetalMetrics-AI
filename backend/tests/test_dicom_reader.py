import unittest
from io import BytesIO
from pydicom.dataset import Dataset, FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid
from backend.ai.clinical_input.dicom_reader import decode_dicom, US_IMAGE
from fastapi import HTTPException
from PIL import Image


def fixture(change=None):
    fm=FileMetaDataset(); fm.TransferSyntaxUID=ExplicitVRLittleEndian
    fm.MediaStorageSOPClassUID=US_IMAGE; fm.MediaStorageSOPInstanceUID=generate_uid()
    fm.ImplementationClassUID=generate_uid()
    ds=FileDataset(None,{},file_meta=fm,preamble=b'\0'*128)
    ds.SOPClassUID=US_IMAGE; ds.SOPInstanceUID=fm.MediaStorageSOPInstanceUID
    ds.Modality='US'; ds.Rows=64; ds.Columns=80; ds.SamplesPerPixel=1
    ds.PhotometricInterpretation='MONOCHROME2'; ds.BitsAllocated=8; ds.BitsStored=8; ds.HighBit=7; ds.PixelRepresentation=0
    ds.PixelData=bytes(range(256))*20
    r=Dataset(); r.RegionSpatialFormat=1; r.RegionDataType=1; r.PhysicalUnitsXDirection=3; r.PhysicalUnitsYDirection=3
    r.RegionLocationMinX0=0; r.RegionLocationMinY0=0; r.RegionLocationMaxX1=79; r.RegionLocationMaxY1=63
    r.PhysicalDeltaX=.02; r.PhysicalDeltaY=.02; ds.SequenceOfUltrasoundRegions=[r]
    if change: change(ds,r)
    f=BytesIO(); ds.save_as(f,enforce_file_format=True); return f.getvalue()

class ReaderTests(unittest.TestCase):
    def test_valid(self):
        result=decode_dicom(fixture()); self.assertAlmostEqual(result.calibration['pixel_size_mm'],.2)
        self.assertEqual(Image.open(BytesIO(result.png)).size,(80,64))
    def test_missing(self):
        self.assertIsNone(decode_dicom(fixture(lambda d,r: delattr(d,'SequenceOfUltrasoundRegions'))).calibration)
    def test_anisotropic(self):
        self.assertIsNone(decode_dicom(fixture(lambda d,r:setattr(r,'PhysicalDeltaY',.03))).calibration)
    def test_units(self):
        self.assertIsNone(decode_dicom(fixture(lambda d,r:setattr(r,'PhysicalUnitsYDirection',4))).calibration)
    def test_partial_region(self):
        self.assertIsNone(decode_dicom(fixture(lambda d,r:setattr(r,'RegionLocationMaxX1',70))).calibration)
    def test_multiple_regions(self):
        self.assertIsNone(decode_dicom(fixture(lambda d,r:setattr(d,'SequenceOfUltrasoundRegions',[r,r]))).calibration)
    def test_zero_scale(self):
        self.assertIsNone(decode_dicom(fixture(lambda d,r:setattr(r,'PhysicalDeltaX',0))).calibration)
    def test_wrong_modality(self):
        with self.assertRaises(HTTPException): decode_dicom(fixture(lambda d,r:setattr(d,'Modality','CT')))
    def test_multiple_frames(self):
        with self.assertRaises(HTTPException): decode_dicom(fixture(lambda d,r:setattr(d,'NumberOfFrames',2)))
    def test_corrupt(self):
        with self.assertRaises(HTTPException): decode_dicom(b'not dicom')
    def test_inverse(self):
        result=decode_dicom(fixture(lambda d,r:setattr(d,'PhotometricInterpretation','MONOCHROME1')))
        self.assertEqual(Image.open(BytesIO(result.png)).getpixel((0,0)),255)

if __name__=='__main__': unittest.main()
