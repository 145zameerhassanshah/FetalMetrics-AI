import { API_BASE, request } from "@/services/api-client";
import type { Study, SavedAnalysis, AnalysisResult } from "./ultrasound.types";
export type { Study, SavedAnalysis, AnalysisResult } from "./ultrasound.types";

export const studiesApi = {
  analyzeAutomatic(image: File, studyId?: string) {
    const form = new FormData();
    form.append("file", image);
    if (studyId) form.append("study_id", studyId);
    return request<AnalysisResult>("/api/v1/studies/automatic", {method: "POST", body: form});
  },

  originalUrl(studyId: string, analysisId: string) {
    return `${API_BASE}/api/v1/studies/${encodeURIComponent(studyId)}/analyses/${encodeURIComponent(analysisId)}/original`;
  },


  list() {
    return request<{ studies: Study[] }>(
      "/api/v1/studies",
    );
  },

  create(code: string) {
    return request<Study>("/api/v1/studies", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ study_code: code }),
    });
  },

  detail(id: string) {
    return request<{
      study: Study;
      analyses: SavedAnalysis[];
    }>(`/api/v1/studies/${encodeURIComponent(id)}`);
  },

  archive(id: string) {
    return request<{ id: string; status: string }>(
      `/api/v1/studies/${encodeURIComponent(id)}/archive`,
      { method: "PATCH" },
    );
  },

  analyze(
    studyId: string,
    image: File,
    pixelSize: number,
  ) {
    const form = new FormData();
    form.append("file", image);
    form.append("pixel_size_mm", String(pixelSize));

    return request<AnalysisResult>(
      `/api/v1/studies/${encodeURIComponent(studyId)}/analyze`,
      {
        method: "POST",
        body: form,
      },
    );
  },

  overlayUrl(studyId: string, analysisId: string) {
    return (
      `${API_BASE}/api/v1/studies/` +
      `${encodeURIComponent(studyId)}/analyses/` +
      `${encodeURIComponent(analysisId)}/overlay`
    );
  },
};
