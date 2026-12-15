import type {
  DatingMethod,
  Pregnancy,
} from "./patient.service";

// =====================================================
// DISPLAY LABELS
// =====================================================

export const DATING_METHOD_LABELS: Record<
  DatingMethod,
  string
> = {
  unknown: "Not Recorded",
  lmp: "Last Menstrual Period",
  ultrasound: "Ultrasound",
  art: "Assisted Reproduction",
  clinician: "Clinician Assessment",
};

export const PREGNANCY_TYPE_OPTIONS = [
  {
    value: "unknown",
    label: "Not Confirmed",
  },
  {
    value: "1",
    label: "Singleton",
  },
  {
    value: "2",
    label: "Twins",
  },
  {
    value: "3",
    label: "Triplets",
  },
  {
    value: "other",
    label: "Multiple Pregnancy",
  },
] as const;

// =====================================================
// DATE UTILITIES
// =====================================================

export function todayDate(): string {

  const date = new Date();

  const month = String(
    date.getMonth() + 1
  ).padStart(2, "0");

  const day = String(
    date.getDate()
  ).padStart(2, "0");

  return `${date.getFullYear()}-${month}-${day}`;

}


export function isValidDate(
  value: string
): boolean {

  if (
    !/^\d{4}-\d{2}-\d{2}$/.test(value)
  ) {
    return false;
  }

  const date = new Date(
    `${value}T00:00:00Z`
  );

  if (
    Number.isNaN(date.getTime())
  ) {
    return false;
  }

  return (
    date.toISOString().slice(0, 10) === value
  );

}


export function formatMedicalDate(
  value?: string | null
): string {

  if (!value) {
    return "Not Recorded";
  }

  if (!isValidDate(value)) {
    return "Invalid Date";
  }

  return new Date(
    `${value}T00:00:00Z`
  ).toLocaleDateString(
    "en-GB",
    {
      day: "2-digit",
      month: "short",
      year: "numeric",
      timeZone: "UTC",
    }
  );

}


export function estimateDueDate(
  lmpDate?: string | null
): string | null {

  if (
    !lmpDate ||
    !isValidDate(lmpDate) ||
    lmpDate > todayDate()
  ) {
    return null;
  }

  const date = new Date(
    `${lmpDate}T00:00:00Z`
  );

  date.setUTCDate(
    date.getUTCDate() + 280
  );

  return date.toISOString().slice(0, 10);

}

// =====================================================
// PREGNANCY DISPLAY
// =====================================================

export function getPregnancyTypeLabel(
  count?: number | null
): string {

  if (!count) {
    return "Not Confirmed";
  }

  if (count === 1) {
    return "Singleton";
  }

  if (count === 2) {
    return "Twins";
  }

  if (count === 3) {
    return "Triplets";
  }

  return `Multiple (${count})`;

}


export function getGestationalAgeLabel(
  pregnancy: Pregnancy
): string {

  if (
    pregnancy.dating_requires_review
  ) {
    return "Review Required";
  }

  if (
    pregnancy.status !== "active"
  ) {
    return "—";
  }

  const age = pregnancy.gestational_age;

  if (!age) {
    return "Not Available";
  }

  return `${age.weeks}w ${age.days}d`;

}


export function getDatingStatusLabel(
  pregnancy: Pregnancy
): string {

  if (
    pregnancy.dating_requires_review ||
    pregnancy.dating_status === "Requires Review"
  ) {
    return "Review Required";
  }

  if (
    pregnancy.dating_confirmed
  ) {
    return "Confirmed";
  }

  if (
    pregnancy.estimated_due_date
  ) {
    return "Pending Review";
  }

  return "Not Recorded";

}


export function getBabyCountLabel(
  count?: number | null
): string {

  if (!count) {
    return "Not Confirmed";
  }

  return count === 1
    ? "1 Baby"
    : `${count} Babies`;

}

// =====================================================
// PREGNANCY PERMISSIONS
// =====================================================

export function canManagePregnancy(
  role?: string | null
): boolean {

  return (
    role === "admin" ||
    role === "clinician"
  );

}


export function canConfirmDating(
  role?: string | null
): boolean {

  return role === "clinician";

}


export function canEditPregnancyDating(
  pregnancy: Pregnancy,
  role?: string | null
): boolean {

  if (
    !canManagePregnancy(role) ||
    pregnancy.status !== "active"
  ) {
    return false;
  }

  if (
    pregnancy.dating_confirmed &&
    role !== "clinician"
  ) {
    return false;
  }

  return true;

}
