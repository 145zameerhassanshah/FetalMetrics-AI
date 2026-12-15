// =====================================================
// PATIENT TYPES
// =====================================================

export type PatientStatus = "active" | "archived";

export type PatientInput = {
  full_name: string;
  date_of_birth: string | null;
  phone: string | null;
  email: string | null;
  address: string | null;
  notes: string | null;
};

export type Patient = PatientInput & {
  id: string;
  patient_code: string;
  status: PatientStatus;
  created_at: number;
  updated_at: number;
};

// =====================================================
// PREGNANCY TYPES
// =====================================================

export type PregnancyStatus =
  | "active"
  | "closed"
  | "archived";

export type DatingMethod =
  | "unknown"
  | "lmp"
  | "ultrasound"
  | "art"
  | "clinician";

export type DatingStatus =
  | "Confirmed"
  | "Provisional"
  | "Requires Review"
  | "Not Available";

export type PregnancyType =
  | "Not Confirmed"
  | "Singleton"
  | "Twins"
  | "Triplets"
  | "Multiple Pregnancy";

// =====================================================
// BABY RECORDS
// =====================================================

export type Fetus = {
  id: string;
  pregnancy_id: string;
  fetus_number: number;
  label: string;
  created_at: number;
};

// =====================================================
// GESTATIONAL AGE
// =====================================================

export type GestationalAge = {
  weeks: number;
  days: number;
  total_days: number;
  as_of: string;
  display: string;
};

// =====================================================
// PREGNANCY INPUT
// =====================================================

export type PregnancyUpdate = {
  lmp_date?: string | null;
  estimated_due_date?: string | null;
  dating_method?: DatingMethod;
  dating_confirmed?: boolean;
  notes?: string | null;
};

export type PregnancyInput = PregnancyUpdate & {
  fetus_count: number | null;
};

// =====================================================
// PREGNANCY RECORD
// =====================================================

export type Pregnancy = {
  id: string;
  patient_id: string;
  pregnancy_number: number;

  status: PregnancyStatus;

  lmp_date: string | null;

  estimated_due_date: string | null;

  dating_method: DatingMethod;

  dating_confirmed: boolean;

  dating_requires_review: boolean;

  dating_status: DatingStatus;

  dating_confirmed_by: string | null;

  dating_confirmed_at: number | null;

  pregnancy_type: PregnancyType;

  fetus_count: number | null;

  fetuses: Fetus[];

  gestational_age: GestationalAge | null;

  notes: string | null;

  created_at: number;

  updated_at: number;
};

// =====================================================
// RESPONSE TYPES
// =====================================================

export type PatientDetail = {
  patient: Patient;
  pregnancies: Pregnancy[];
};

export type PatientListResponse = {
  patients: Patient[];
  total: number;
  page_size: number;
  offset: number;
};

export type RecordStatusResponse = {
  id: string;
  status: string;
};

export type ConfirmDatingInput = {
  lmp_date: string | null;
  estimated_due_date: string;
  dating_method: Exclude<
    DatingMethod,
    "unknown"
  >;
};

