import type {
  AnalysisStatus,
  ExaminationGestationalAge,
  ExaminationImage,
} from "./examination.types";


export const MAX_UPLOAD_SIZE =
  10 * 1024 * 1024;


export const SUPPORTED_IMAGE_TYPES = [
  "image/png",
  "image/jpeg",
  "application/dicom",
];


// Professional analysis labels

export const ANALYSIS_STATUS_LABELS: Record<
  AnalysisStatus,
  string
> = {
  pending: "Awaiting Analysis",
  processing: "Processing",
  completed: "Experimental Measurement Generated",
  scale_unavailable: "Scale Unavailable",
  failed: "Analysis Failed",
};


export function getAnalysisStatusLabel(
  status: AnalysisStatus,
  quality?: ExaminationImage["technical_quality"]
): string {
  if (status === "failed" && quality?.dual_check?.status === "withheld") return "Measurement Withheld";
  return ANALYSIS_STATUS_LABELS[status];
}


// Local date without UTC date shifting

export function todayDate(): string {
  const now = new Date();

  const year = now.getFullYear();

  const month = String(
    now.getMonth() + 1
  ).padStart(2, "0");

  const day = String(
    now.getDate()
  ).padStart(2, "0");

  return `${year}-${month}-${day}`;
}


// Format examination date

export function formatExaminationDate(
  value: string | null | undefined
): string {
  if (!value) {
    return "Not Recorded";
  }

  const date = new Date(
    `${value.slice(0, 10)}T00:00:00`
  );

  if (Number.isNaN(date.getTime())) {
    return "Not Recorded";
  }

  return new Intl.DateTimeFormat("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(date);
}


// Format gestational age

export function formatGestationalAge(
  value: ExaminationGestationalAge | null
): string {
  if (!value) {
    return "Gestational age unavailable";
  }

  return value.dating_confirmed ? `${value.weeks}w ${value.days}d` : "Requires dating confirmation";
}


// Format head circumference

export function formatHC(
  value: number | null | undefined
): string {
  if (
    typeof value !== "number" ||
    !Number.isFinite(value) ||
    value <= 0
  ) {
    return "Not Available";
  }

  return `${value.toFixed(1)} mm`;
}


// Format image size

export function formatFileSize(
  bytes: number
): string {
  if (
    !Number.isFinite(bytes) ||
    bytes < 0
  ) {
    return "Unknown";
  }

  if (bytes < 1024) {
    return `${bytes} B`;
  }

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return (
    `${(bytes / (1024 * 1024)).toFixed(2)} MB`
  );
}


// Format calibration source

export function formatCalibrationSource(
  source: string | null
): string {
  if (!source) {
    return "Not Available";
  }

  if (source === "HC18_REFERENCE") {
    return "HC18 reference scale";
  }

  if(source === "DICOM_US_REGION") return "DICOM ultrasound region metadata (research)";
  if(source === "CLINICIAN_RULER") return "Clinician-confirmed device ruler";
  return source;
}


// Format measurement scale

export function formatMeasurementScale(
  value: number | null
): string {
  if (
    value === null ||
    !Number.isFinite(value) ||
    value <= 0
  ) {
    return "Not Available";
  }

  return `${value.toFixed(6)} mm/px`;
}


// Upload validation

export function validateUltrasoundFile(
  file: File
): string | null {
  if (!file.size) {
    return "The selected image is empty.";
  }

  if (file.size > MAX_UPLOAD_SIZE) {
    return "Image size must not exceed 10 MB.";
  }

  const extensionValid =
    /\.(png|jpe?g|dcm|dicom)$/i.test(file.name);

  const mimeValid =
    SUPPORTED_IMAGE_TYPES.includes(file.type);

  if (
    !mimeValid &&
    !((file.type === "" || file.type === "application/octet-stream") && extensionValid)
  ) {
    return "Select a PNG, JPEG or supported DICOM image.";
  }

  return null;
}


// Check if an image has a saved measurement

export function hasMeasurement(
  image: ExaminationImage
): boolean {
  return (
    image.analysis_status === "completed" &&
    typeof image.hc_mm === "number" &&
    Number.isFinite(image.hc_mm) &&
    image.hc_mm > 0 &&
    typeof image.pixel_size_mm === "number" &&
    Number.isFinite(image.pixel_size_mm) &&
    image.pixel_size_mm > 0 &&
    Boolean(image.calibration_source)
  );
}


// Determine whether analysis can be retried

export function canRetryAnalysis(
  image: ExaminationImage
): boolean {
  return (
    image.analysis_status === "failed" ||
    image.analysis_status === "pending" ||
    image.analysis_status === "scale_unavailable"
  );
}


// API error message

export function errorText(
  error: unknown
): string {
  return error instanceof Error
    ? error.message
    : "Unable to complete the request.";
}
