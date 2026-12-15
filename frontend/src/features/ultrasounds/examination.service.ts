import { request } from "@/services/api-client";

import type {
  ExaminationCreate,
  ExaminationUpdate,
  ExaminationDetail,
  ExaminationFilters,
  ExaminationListResponse,
  ExaminationUploadResponse,
  ExaminationAnalysisResponse,
  ExaminationStatusResponse,
  MeasurementComparisonResponse,
} from "./examination.types";


const BASE = "/api/v1/examinations";


// Encode path identifiers

function encodeId(id: string): string {
  return encodeURIComponent(id);
}


// Build examination query parameters

function buildQuery(
  filters: ExaminationFilters = {}
): string {
  const params = new URLSearchParams();

  if (filters.q?.trim()) {
    params.set("q", filters.q.trim());
  }

  if (filters.patient_id) {
    params.set("patient_id", filters.patient_id);
  }

  if (filters.pregnancy_id) {
    params.set(
      "pregnancy_id",
      filters.pregnancy_id
    );
  }

  if (filters.fetus_id) {
    params.set("fetus_id", filters.fetus_id);
  }

  params.set(
    "archived",
    String(filters.archived ?? false)
  );

  params.set(
    "offset",
    String(filters.offset ?? 0)
  );

  params.set(
    "page_size",
    String(filters.page_size ?? 50)
  );

  return params.toString();
}


// Create multipart image request

function imageForm(file: File): FormData {
  const form = new FormData();

  form.append("file", file, file.name);

  return form;
}


// Examination API

export const examinationApi = {

  // 1. List and search examinations

  list(
    filters: ExaminationFilters = {}
  ): Promise<ExaminationListResponse> {
    return request<ExaminationListResponse>(
      `${BASE}?${buildQuery(filters)}`
    );
  },


  // 2. Register new examination

  create(
    payload: ExaminationCreate
  ): Promise<ExaminationDetail> {
    return request<ExaminationDetail>(
      BASE,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      }
    );
  },


  // 3. Get complete examination details

  detail(
    examinationId: string
  ): Promise<ExaminationDetail> {
    return request<ExaminationDetail>(
      `${BASE}/${encodeId(examinationId)}`
    );
  },


  // 4. Update examination information

  update(
    examinationId: string,
    payload: ExaminationUpdate
  ): Promise<ExaminationDetail> {
    return request<ExaminationDetail>(
      `${BASE}/${encodeId(examinationId)}`,
      {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      }
    );
  },


  // 5. Archive examination

  archive(
    examinationId: string
  ): Promise<ExaminationStatusResponse> {
    return request<ExaminationStatusResponse>(
      `${BASE}/${encodeId(examinationId)}/archive`,
      {
        method: "PATCH",
      }
    );
  },


  // 6. Restore examination

  restore(
    examinationId: string
  ): Promise<ExaminationStatusResponse> {
    return request<ExaminationStatusResponse>(
      `${BASE}/${encodeId(examinationId)}/restore`,
      {
        method: "PATCH",
      }
    );
  },


  // 7. Upload image without analysis

  upload(
    examinationId: string,
    file: File
  ): Promise<ExaminationUploadResponse> {
    return request<ExaminationUploadResponse>(
      `${BASE}/${encodeId(examinationId)}/images`,
      {
        method: "POST",
        body: imageForm(file),
      }
    );
  },


  // 8. Upload and automatically analyze

  analyzeAutomatic(
    examinationId: string,
    file: File
  ): Promise<ExaminationAnalysisResponse> {
    return request<ExaminationAnalysisResponse>(
      `${BASE}/${encodeId(examinationId)}/automatic`,
      {
        method: "POST",
        body: imageForm(file),
      }
    );
  },


  // 9. Analyze or retry an existing image

  analyzeImage(
    examinationId: string,
    imageId: string
  ): Promise<ExaminationAnalysisResponse> {
    return request<ExaminationAnalysisResponse>(
      `${BASE}/${encodeId(examinationId)}` +
        `/images/${encodeId(imageId)}/analyze`,
      {
        method: "POST",
      }
    );
  },


  // 10. Protected original image URL

  originalUrl(
    examinationId: string,
    imageId: string
  ): string {
    return (
      `${BASE}/${encodeId(examinationId)}` +
      `/images/${encodeId(imageId)}/original`
    );
  },


  // 11. Protected overlay URL

  overlayUrl(
    examinationId: string,
    imageId: string
  ): string {
    return (
      `${BASE}/${encodeId(examinationId)}` +
      `/images/${encodeId(imageId)}/overlay`
    );
  },


  // 12. Measurement comparison

  compare(
    patientId: string,
    pregnancyId: string,
    fetusId: string
  ): Promise<MeasurementComparisonResponse> {
    const params = new URLSearchParams({
      patient_id: patientId,
      pregnancy_id: pregnancyId,
      fetus_id: fetusId,
    });

    return request<MeasurementComparisonResponse>(
      `${BASE}/measurements/compare?${params.toString()}`
    );
  },
};
