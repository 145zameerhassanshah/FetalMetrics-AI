
export interface Study {
  id: string;
  study_code: string;
  status: "active" | "archived";
  created_at: string;
  updated_at?: string;
  analysis_count?: number;
}

export interface SavedAnalysis {
  id: string;
  study_id: string;
  created_at: string;
  model: string;
  status: string;
  hc_mm: number | null;
  pixel_size_mm: number;
  image_width?: number | null;
  image_height?: number | null;
  reliability_assessed?: boolean;
  warning?: string | null;
  message?: string | null;
}

export interface AnalysisResult {
  study_id: string;
  analysis_id: string;
  status: string;
  model?: string;
  hc_mm: number | null;
  overlay_base64?: string | null;
  warning?: string;
  message?: string;
}

