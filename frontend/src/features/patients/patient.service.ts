import { request } from "@/services/api-client";

import type { PatientInput, Patient, PregnancyUpdate, PregnancyInput, Pregnancy, PatientDetail, PatientListResponse, RecordStatusResponse, ConfirmDatingInput } from "./patient.types";
export type * from "./patient.types";

// =====================================================
// API CONFIGURATION
// =====================================================

const BASE = "/api/v1/patients";

function patientUrl(id: string): string {

  return `${BASE}/${encodeURIComponent(id)}`;

}

function pregnanciesUrl(
  patientId: string
): string {

  return `${patientUrl(patientId)}/pregnancies`;

}

function pregnancyUrl(
  patientId: string,
  pregnancyId: string
): string {

  return (
    `${pregnanciesUrl(patientId)}/` +
    encodeURIComponent(pregnancyId)
  );

}

function json(
  method: string,
  body: unknown
): RequestInit {

  return {
    method,
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
  };

}

// =====================================================
// PATIENT MANAGEMENT API
// =====================================================

export const patientsApi = {

  // List and search patients

  list(
    q: string = "",
    archived: boolean = false,
    offset: number = 0
  ) {

    const params = new URLSearchParams({
      q: q.trim(),
      archived: String(archived),
      offset: String(offset),
    });

    return request<PatientListResponse>(
      `${BASE}?${params.toString()}`
    );

  },

  // Patient profile

  detail(id: string) {

    return request<PatientDetail>(
      patientUrl(id)
    );

  },

  // Create or update patient

  save(
    patient: PatientInput,
    id?: string,
    confirmDuplicate: boolean = false
  ) {

    if (id) {

      return request<Patient>(
        patientUrl(id),
        json("PUT", patient)
      );

    }

    return request<Patient>(
      BASE,
      json("POST", {
        ...patient,
        confirm_duplicate: confirmDuplicate,
      })
    );

  },

  // Archive patient

  archive(id: string) {

    return request<RecordStatusResponse>(
      `${patientUrl(id)}/archive`,
      {
        method: "PATCH",
      }
    );

  },

  // Restore patient

  restore(id: string) {

    return request<RecordStatusResponse>(
      `${patientUrl(id)}/restore`,
      {
        method: "PATCH",
      }
    );

  },

  // Register pregnancy

  pregnancy(
    patientId: string,
    data: PregnancyInput
  ) {

    return request<Pregnancy>(
      pregnanciesUrl(patientId),
      json("POST", data)
    );

  },

  // Individual pregnancy details

  pregnancyDetail(
    patientId: string,
    pregnancyId: string
  ) {

    return request<Pregnancy>(
      pregnancyUrl(
        patientId,
        pregnancyId
      )
    );

  },

  // Update pregnancy

  updatePregnancy(
    patientId: string,
    pregnancyId: string,
    data: PregnancyUpdate
  ) {

    // Only accepted fields are sent.
    // Existing fetus identities are not modified.

    const payload: PregnancyUpdate = {

      lmp_date: data.lmp_date,

      estimated_due_date:
        data.estimated_due_date,

      dating_method:
        data.dating_method,

      dating_confirmed:
        data.dating_confirmed,

      notes:
        data.notes,

    };

    return request<Pregnancy>(
      pregnancyUrl(
        patientId,
        pregnancyId
      ),
      json("PUT", payload)
    );

  },

  // Confirm pregnancy dating

  confirmDating(
    patientId: string,
    pregnancyId: string,
    data: ConfirmDatingInput
  ) {

    return request<Pregnancy>(
      pregnancyUrl(
        patientId,
        pregnancyId
      ),
      json("PUT", {
        ...data,
        dating_confirmed: true,
      })
    );

  },

  // Confirm number of babies

  confirmFetuses(
    patientId: string,
    pregnancyId: string,
    fetusCount: number
  ) {

    return request<Pregnancy>(
      `${pregnancyUrl(
        patientId,
        pregnancyId
      )}/confirm-fetuses`,
      json("PATCH", {
        fetus_count: fetusCount,
      })
    );

  },

  // Close pregnancy

  close(
    patientId: string,
    pregnancyId: string
  ) {

    return request<RecordStatusResponse>(
      `${pregnancyUrl(
        patientId,
        pregnancyId
      )}/close`,
      {
        method: "PATCH",
      }
    );

  },

};
