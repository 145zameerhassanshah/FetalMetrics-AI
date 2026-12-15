"use client";

import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { LoaderCircle } from "lucide-react";

import {
  ExaminationWorkspace,
} from "@/features/ultrasounds/examination-workspace";


function UltrasoundPageContent() {
  const searchParams = useSearchParams();

  const patientId =
    searchParams.get("patientId") || undefined;

  const scanId = searchParams.get("scanId") || undefined;
  const imageId = searchParams.get("imageId") || undefined;
  const startNew = !scanId && searchParams.get("action") === "new";
  const requestId = searchParams.get("requestId") || "";

  return (
    <ExaminationWorkspace
      key={`${patientId ?? "all"}-${scanId ?? ""}-${imageId ?? ""}-${startNew}-${requestId}`}
      patientId={patientId}
      initialScanId={scanId}
      initialImageId={imageId}
      startNew={startNew}
    />
  );
}


export default function UltrasoundsPage() {
  return (
    <Suspense
      fallback={
        <div className="fm-pm-card">
          <div
            className="fm-pm-empty"
            role="status"
          >
            <LoaderCircle
              size={30}
              className="fm-spin"
            />
            <p>Loading ultrasound scans...</p>
          </div>
        </div>
      }
    >
      <UltrasoundPageContent />
    </Suspense>
  );
}
