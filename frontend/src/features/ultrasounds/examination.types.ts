export type ExaminationStatus =
  | "active"
  | "archived";

export type AnalysisStatus =
  | "pending"
  | "processing"
  | "completed"
  | "scale_unavailable"
  | "failed";

export type DatingMethod =
  | "unknown"
  | "lmp"
  | "ultrasound"
  | "art"
  | "clinician";


// Examination registration

export interface ExaminationCreate {
  patient_id: string;
  pregnancy_id: string;
  fetus_id: string;
  examination_date: string;
  laboratory_name: string | null;
}

export interface ExaminationUpdate {
  examination_date?: string;
  laboratory_name?: string | null;
}


// Patient information

export interface ExaminationPatient {
  id: string;
  patient_code: string;
  full_name: string;
  date_of_birth: string | null;
  status: string;
}


// Pregnancy information

export interface ExaminationPregnancy {
  id: string;
  pregnancy_number: number;
  status: string;
  lmp_date: string | null;
  estimated_due_date: string | null;
  dating_method: DatingMethod;
  dating_confirmed: boolean;
}


// Individual baby information

export interface ExaminationFetus {
  id: string;
  fetus_number: number;
  label: string;
}


// Gestational age at examination date

export interface ExaminationGestationalAge {
  weeks: number;
  days: number;
  total_days: number;
  as_of: string;
  display: string;
  dating_confirmed: boolean;
}


// Ultrasound image and AI result

export interface TechnicalQuality { dual_check?: {policy:string;status:"withheld"|"checks_passed";difference_mm:number|null;mask_overlap:number|null;reasons:string[]} | null; status: "check_required" | "no_flags"; flags: string[]; reflection_check?: {status: "measured" | "repeat_failed" | "unavailable"; difference_mm: number | null} | null }
export interface ReferenceErrorBand { absolute_error_bound_mm: number; successful_groups: number; failed_cases: number; calibration_cases: number; nominal_coverage: number; scope: string }
export interface ExaminationImage {
  technical_quality?: TechnicalQuality | null;
  reference_error_band?: ReferenceErrorBand | null;
  id: string;
  study_id: string;
  original_filename: string;

  mime_type: "image/png" | "image/jpeg" | "application/dicom";

  file_size: number;
  image_width: number;
  image_height: number;

  analysis_status: AnalysisStatus;

  calibration_source: string | null;
  pixel_size_mm: number | null;
  hc_mm: number | null;

  model_code: string | null;
  analysis_message: string | null;

  original_url: string;
  overlay_url: string | null;

  created_at: number;
  updated_at: number;
}


// Examination summary

export interface ExaminationSummary {
  id: string;
  study_code: string;

  status: ExaminationStatus;

  examination_date: string;
  laboratory_name: string | null;

  patient: ExaminationPatient;
  pregnancy: ExaminationPregnancy;
  fetus: ExaminationFetus;

  gestational_age:
    | ExaminationGestationalAge
    | null;

  image_count: number;
  completed_count: number;

  created_at: string;
  updated_at: string;
}


// Complete examination details

export interface ExaminationDetail
  extends ExaminationSummary {
  images: ExaminationImage[];
}


// Examination list

export interface ExaminationListResponse {
  examinations: ExaminationSummary[];
  total: number;
  page_size: number;
  offset: number;
}


// Examination filters

export interface ExaminationFilters {
  q?: string;
  patient_id?: string;
  pregnancy_id?: string;
  fetus_id?: string;
  archived?: boolean;
  offset?: number;
  page_size?: number;
}


// Image upload response

export interface ExaminationUploadResponse {
  examination_id: string;
  image: ExaminationImage;
  message: string;
}


// Analysis response

export interface ExaminationAnalysisResponse {
  examination_id: string;
  image: ExaminationImage;
  message: string;
}


// Archive and restore response

export interface ExaminationStatusResponse {
  id: string;
  status: ExaminationStatus;
}


// Measurement history

export interface MeasurementHistoryPoint {
  examination_id: string;
  study_code: string;
  image_id: string;

  examination_date: string;
  laboratory_name: string | null;

  gestational_age:
    | ExaminationGestationalAge
    | null;

  hc_mm: number;
  calibration_source: string;
  model_code: string | null;
}


// Measurement comparison

export interface MeasurementComparisonResponse {
  patient_id: string;
  pregnancy_id: string;
  fetus_id: string;
  fetus_label: string;

  measurement: "HC";
  unit: "mm";

  measurements: MeasurementHistoryPoint[];

  total_measurements: number;

  latest_hc_mm: number | null;
  previous_hc_mm: number | null;
  difference_mm: number | null;
}
