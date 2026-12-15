"use client";

import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from "react";

import {
  ArrowLeft,
  UserRound,
  Baby,
  CalendarDays,
  Building2,
  ScanLine,
  Activity,
  ImageIcon,
  UploadCloud,
  RefreshCw,
  LoaderCircle,
  Archive,
  ArchiveRestore,
  Pencil,
  Save,
  X,
  AlertTriangle,
  FileText,
  Ruler,
  History,
} from "lucide-react";

import { useSession } from "@/features/auth/session-gate";
import { toast } from "@/services/toast";

import { ScanImage } from "./scan-image";
import { ExaminationReport } from "./examination-report";
import { ReportVersions } from "./report-versions";
import { RulerCalibration } from "./ruler-calibration";
import { MeasurementQuality } from "./measurement-quality";
import { ExaminationReview } from "./examination-review";
import { examinationApi } from "./examination.service";

import type {
  ExaminationDetail as ScanDetail,
  ExaminationImage,
} from "./examination.types";

import {
  todayDate,
  formatExaminationDate,
  formatGestationalAge,
  formatHC,
  formatFileSize,
  formatMeasurementScale,
  formatCalibrationSource,
  getAnalysisStatusLabel,
  validateUltrasoundFile,
  hasMeasurement,
  canRetryAnalysis,
  errorText,
} from "./examination.utils";


// Component properties

interface ExaminationDetailProps {
  examination: ScanDetail;
  initialImageId?: string;
  onBack: () => void;
  onUpdated: (
    examination: ScanDetail
  ) => void | Promise<void>;
  onCompare?: (
    patientId: string,
    pregnancyId: string,
    fetusId: string
  ) => void;
}


// Protected ultrasound image

// Main scan detail component

export function ExaminationDetail({
  examination,
  initialImageId,
  onBack,
  onUpdated,
  onCompare,
}: ExaminationDetailProps) {
  const session=useSession();
  const canWrite=!!session?.permissions.includes("scans.write");
  const canCalibrate=session?.role==="clinician"&&canWrite&&session.permissions.includes("reviews.write");

  const [record, setRecord] =
    useState<ScanDetail>(examination);

  const [selectedImageId, setSelectedImageId] =
    useState(
      examination.images.find(i => i.id === initialImageId)?.id ?? examination.images[0]?.id ?? ""
    );

  const [viewerMode,setViewerMode]=useState<"original"|"overlay"|"both">("overlay");
  const [showReport,setShowReport] = useState(false);
  const [reportRevision,setReportRevision] = useState(0);
  const [busy, setBusy] = useState(false);

  const [stage, setStage] = useState("");

  const [error, setError] = useState("");

  const [editing, setEditing] =
    useState(false);

  const [scanDate, setScanDate] =
    useState(examination.examination_date);

  const [laboratory, setLaboratory] =
    useState(examination.laboratory_name ?? "");

  const [confirmation, setConfirmation] =
    useState<"archive" | "restore" | null>(
      null
    );

  const reportRef = useRef<HTMLDivElement>(null);
  useEffect(()=>{if(showReport)reportRef.current?.scrollIntoView({block:'start'});},[showReport]);
  const lock = useRef(false);

  const inputRef =
    useRef<HTMLInputElement | null>(null);


  // Synchronize updated scan records

  useEffect(() => {
    setRecord(examination);

    setSelectedImageId((current) => {
      const exists = examination.images.some(
        (image) => image.id === current
      );

      return exists
        ? current
        : examination.images[0]?.id ?? "";
    });

  }, [examination]);


  const selectedImage =
    record.images.find(
      (image) => image.id === selectedImageId
    ) ?? record.images[0] ?? null;


  const isActive =
    record.status === "active";


  const canModify =
    isActive &&
    record.patient.status === "active" &&
    record.pregnancy.status === "active";


  const processing =
    record.images.some(
      (image) =>
        image.analysis_status === "processing"
    );


  const actionsDisabled =
    busy || processing || !canWrite;


  const measurementAvailable =
    selectedImage
      ? hasMeasurement(selectedImage)
      : false;


  // Refresh actual database record

  async function refreshRecord(
    imageId?: string
  ) {
    const updated =
      await examinationApi.detail(record.id);

    setRecord(updated);

    if (imageId) {
      setSelectedImageId(imageId);
    } else {
      setSelectedImageId((current) => {
        return updated.images.some(
          (image) => image.id === current
        )
          ? current
          : updated.images[0]?.id ?? "";
      });
    }

    await onUpdated(updated);

    return updated;
  }


  // Shared operation handling

  async function runAction(
    label: string,
    action: () => Promise<void>
  ) {
    if (lock.current) return;

    lock.current = true;

    setBusy(true);
    setStage(label);
    setError("");

    try {
      await action();

    } catch (err) {
      const message = errorText(err);

      setError(message);

      toast.error(
        "Unable to complete request",
        message
      );

    } finally {
      lock.current = false;

      setBusy(false);
      setStage("");
    }
  }


  // Refresh button

  function refresh() {
    void runAction(
      "Refreshing scan...",
      async () => {
        await refreshRecord();
      }
    );
  }


  // Analysis notifications

  function notifyAnalysis(
    image: ExaminationImage
  ) {
    switch (image.analysis_status) {

      case "completed":
        toast.success(
          "Measurement generated",
          "Review the AI measurement."
        );
        break;

      case "scale_unavailable":
        toast.success(
          "Ultrasound saved",
          "Measurement scale unavailable."
        );
        break;

      case "failed":
        toast.error(
          "Analysis unsuccessful",
          "The original ultrasound is saved."
        );
        break;

      default:
        toast.success(
          "Ultrasound saved"
        );
    }
  }


  // Upload additional ultrasound

  function uploadImage(file?: File) {
    if (
      !file ||
      !canModify ||
      actionsDisabled
    ) return;

    const validation =
      validateUltrasoundFile(file);

    if (validation) {
      toast.error(
        "Invalid ultrasound image",
        validation
      );

      return;
    }

    void runAction(
      "Uploading and analyzing ultrasound...",
      async () => {

        try {
          const result =
            await examinationApi.analyzeAutomatic(
              record.id,
              file
            );

          notifyAnalysis(result.image);

          await refreshRecord(
            result.image.id
          );

        } catch (err) {

          // The original image may already have
          // been saved before analysis failed.

          try {
            await refreshRecord();
          } catch {
            // Preserve the original API error.
          }

          throw err;
        }
      }
    );
  }


  // Retry analysis of an existing image

  function retryAnalysis() {
    if (
      !selectedImage ||
      !canModify ||
      actionsDisabled ||
      !canRetryAnalysis(selectedImage)
    ) return;

    const imageId = selectedImage.id;

    void runAction(
      "Analyzing ultrasound...",
      async () => {

        try {
          const result =
            await examinationApi.analyzeImage(
              record.id,
              imageId
            );

          notifyAnalysis(result.image);

          await refreshRecord(imageId);

        } catch (err) {

          try {
            await refreshRecord(imageId);
          } catch {
            // Preserve the original error.
          }

          throw err;
        }
      }
    );
  }


  // Edit scan details

  function startEditing() {
    if (
      actionsDisabled ||
      !canModify
    ) return;

    setScanDate(
      record.examination_date
    );

    setLaboratory(
      record.laboratory_name ?? ""
    );

    setEditing(true);
    setError("");
  }


  function saveDetails(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    if (
      !canModify ||
      actionsDisabled
    ) return;

    if (
      !scanDate ||
      scanDate > todayDate()
    ) {
      toast.error(
        "Enter a valid scan date."
      );

      return;
    }

    void runAction(
      "Saving scan details...",
      async () => {
        const updated =
          await examinationApi.update(
            record.id,
            {
              examination_date: scanDate,
              laboratory_name:
                laboratory.trim() || null,
            }
          );

        setRecord(updated);
        setEditing(false);

        await onUpdated(updated);

        toast.success(
          "Scan details updated"
        );
      }
    );
  }


  // Archive and restore

  function confirmStatusChange() {
    if (
      !confirmation ||
      actionsDisabled
    ) return;

    const action = confirmation;

    void runAction(
      action === "archive"
        ? "Archiving scan..."
        : "Restoring scan...",
      async () => {

        if (action === "archive") {
          await examinationApi.archive(
            record.id
          );
        } else {
          await examinationApi.restore(
            record.id
          );
        }

        setConfirmation(null);
        setEditing(false);

        await refreshRecord();

        toast.success(
          action === "archive"
            ? "Scan archived"
            : "Scan restored"
        );
      }
    );
  }


  // Open measurement history

  function openComparison() {
    onCompare?.(
      record.patient.id,
      record.pregnancy.id,
      record.fetus.id
    );
  }


  return (
    <div className="fm-exam-detail">

      {/* Page heading */}

      <header className="fm-pm-heading">

        <div>
          <button
            type="button"
            className="fm-pm-secondary fm-pm-back"
            disabled={busy}
            onClick={onBack}
          >
            <ArrowLeft size={17} />
            All Scans
          </button>

          <h1>Scan Details</h1>

          <p className="fm-pm-description">
            {record.study_code}
          </p>
        </div>

        <div className="fm-pm-profile-actions">
          <button className="fm-primary-button" type="button" disabled={busy || processing} onClick={()=>setShowReport(x=>!x)}><FileText size={17}/>{showReport?'Hide report':'View report'}</button>
          <button
            type="button"
            className="fm-pm-secondary"
            disabled={busy}
            onClick={refresh}
          >
            <RefreshCw size={17} />
            Refresh
          </button>

          {canModify && (
            <button
              type="button"
              className="fm-pm-secondary"
              disabled={actionsDisabled}
              onClick={startEditing}
            >
              <Pencil size={17} />
              Edit Details
            </button>
          )}

          <button
            type="button"
            className="fm-pm-secondary"
            disabled={actionsDisabled}
            onClick={() =>
              setConfirmation(
                isActive
                  ? "archive"
                  : "restore"
              )
            }
          >
            {isActive ? (
              <Archive size={17} />
            ) : (
              <ArchiveRestore size={17} />
            )}

            {isActive
              ? "Archive"
              : "Restore"}
          </button>

        </div>
      </header>


      {/* Errors and progress */}

      {error && (
        <div
          className="fm-pm-warning"
          role="alert"
        >
          <AlertTriangle size={21} />

          <div>
            <strong>Request unsuccessful</strong>
            <p>{error}</p>
          </div>
        </div>
      )}

      {(busy || processing) && (
        <div
          className="fm-exam-processing"
          role="status"
        >
          <LoaderCircle
            size={21}
            className="fm-spin"
          />

          {stage || "Analysis in progress"}
        </div>
      )}


      {/* Patient information */}

      <section className="fm-pm-card">

        <div className="fm-pm-profile">

          <div className="fm-pm-avatar">
            <UserRound size={28} />
          </div>

          <div className="fm-pm-profile-info">

            <h2>
              {record.patient.full_name}
            </h2>

            <div className="fm-pm-profile-meta">

              <span>
                {record.patient.patient_code}
              </span>

              <span
                className="fm-pm-status"
                data-status={record.status}
              >
                {record.status}
              </span>

            </div>
          </div>

        </div>

        <div className="fm-pm-details-grid">

          {[
            {
              icon: Baby,
              label: "Pregnancy",
              value:
                `Pregnancy ${String(
                  record.pregnancy.pregnancy_number
                ).padStart(2, "0")}`,
            },
            {
              icon: Baby,
              label: "Baby",
              value: record.fetus.label,
            },
            {
              icon: CalendarDays,
              label: "Scan Date",
              value: formatExaminationDate(
                record.examination_date
              ),
            },
            {
              icon: Building2,
              label: "Laboratory / Hospital",
              value:
                record.laboratory_name ??
                "Not recorded",
            },
            {
              icon: Activity,
              label: "Gestational Age",
              value:
                formatGestationalAge(
                  record.gestational_age
                ),
            },
            {
              icon: CalendarDays,
              label: "Estimated Due Date",
              value: formatExaminationDate(
                record.pregnancy
                  .estimated_due_date
              ),
            },
          ].map((item) => {

            const Icon = item.icon;

            return (
              <div
                className="fm-pm-detail"
                key={item.label}
              >
                <Icon size={19} />

                <div>
                  <small>{item.label}</small>
                  <strong>{item.value}</strong>
                </div>
              </div>
            );
          })}

        </div>

        {record.gestational_age &&
          !record.gestational_age
            .dating_confirmed && (
            <p className="fm-pm-description">
              Gestational age is based on
              unconfirmed pregnancy dating.
            </p>
          )}

      </section>


      {/* Edit scan information */}

      {editing && (
        <section className="fm-pm-card">

          <div className="fm-pm-heading">

            <h2>Edit Scan Details</h2>

            <button
              type="button"
              className="fm-pm-icon-button"
              disabled={busy}
              aria-label="Close editing"
              onClick={() =>
                setEditing(false)
              }
            >
              <X size={20} />
            </button>

          </div>

          <form onSubmit={saveDetails}>

            <div className="fm-pm-form-grid">

              <label>
                Scan Date

                <input
                  type="date"
                  value={scanDate}
                  max={todayDate()}
                  required
                  disabled={busy}
                  onChange={(event) =>
                    setScanDate(
                      event.target.value
                    )
                  }
                />
              </label>

              <label>
                Laboratory / Hospital

                <input
                  type="text"
                  value={laboratory}
                  maxLength={150}
                  disabled={busy}
                  onChange={(event) =>
                    setLaboratory(
                      event.target.value
                    )
                  }
                />
              </label>

            </div>

            <div className="fm-pm-actions">

              <button
                type="button"
                className="fm-pm-secondary"
                disabled={busy}
                onClick={() =>
                  setEditing(false)
                }
              >
                Cancel
              </button>

              <button
                type="submit"
                className="fm-primary-button"
                disabled={busy}
              >
                <Save size={17} />
                Save Changes
              </button>

            </div>

          </form>
        </section>
      )}


      {/* Ultrasound images */}

      <div className="fm-product-scan-grid">
      <section className="fm-pm-card">

        <div className="fm-pm-heading">

          <div className="fm-pm-section-heading">

            <div className="fm-pm-icon">
              <ScanLine size={23} />
            </div>

            <div>
              <h2>Ultrasound Images</h2>

              <p>
                {record.images.length}{" "}
                {record.images.length === 1
                  ? "image"
                  : "images"} saved
              </p>
            </div>

          </div>

          <input
            ref={inputRef}
            type="file"
            accept=".png,.jpg,.jpeg,.dcm,.dicom,image/png,image/jpeg,application/dicom"
            hidden
            disabled={actionsDisabled}
            onChange={(event) => {

              uploadImage(
                event.target.files?.[0]
              );

              event.target.value = "";
            }}
          />

          {canModify && (
            <button
              type="button"
              className="fm-primary-button"
              disabled={actionsDisabled}
              onClick={() =>
                inputRef.current?.click()
              }
            >
              <UploadCloud size={18} />
              Add Ultrasound
            </button>
          )}

        </div>


        {record.images.length>0 && <label className="fm-product-image-select">Selected ultrasound<select value={selectedImage?.id??''} disabled={busy} onChange={e=>setSelectedImageId(e.target.value)}>{record.images.map((img,index)=><option key={img.id} value={img.id}>Image {index+1} · {getAnalysisStatusLabel(img.analysis_status, img.technical_quality)} · {img.original_filename}</option>)}</select></label>}
        {selectedImage ? (
          <>
            <div className="fm-product-view-switch" role="group" aria-label="Image view">{([['original','Original'],['overlay','AI overlay'],['both','Side by side']] as const).map(([mode,label])=><button key={mode} type="button" className="fm-pm-secondary" aria-pressed={(selectedImage.overlay_url?viewerMode:'original')===mode} disabled={mode!=='original'&&!selectedImage.overlay_url} onClick={()=>setViewerMode(mode)}>{label}</button>)}</div>
            <div className="fm-exam-image-grid" data-view={selectedImage.overlay_url?viewerMode:'original'}>
              {(viewerMode!=='overlay'||!selectedImage.overlay_url)&&<ScanImage
                title="Original Ultrasound"
                src={
                  examinationApi.originalUrl(
                    record.id,
                    selectedImage.id
                  )
                }
              />}

              {viewerMode!=='original'&&selectedImage.overlay_url&&<ScanImage
                title="AI Measurement Overlay"
                src={
                  selectedImage.overlay_url
                    ? examinationApi.overlayUrl(
                        record.id,
                        selectedImage.id
                      ) +
                      `?v=${selectedImage.updated_at}`
                    : null
                }
              />}

            </div>


            <div className="fm-exam-image-meta">

              <span>
                {selectedImage.image_width}
                {" × "}
                {selectedImage.image_height}
              </span>

              <span>
                {formatFileSize(
                  selectedImage.file_size
                )}
              </span>

              <span>
                {selectedImage.original_filename}
              </span>

            </div>

          </>
        ) : (
          <div className="fm-pm-empty">

            <ScanLine size={40} />

            <h3>No Ultrasound Images</h3>

            <p>
              Upload an ultrasound to this scan.
            </p>

          </div>
        )}

      </section>


      <div className="fm-product-measurement-column">
      {/* Actual measurement results */}

      {selectedImage && (
        <section className="fm-pm-card">

          <div className="fm-pm-heading">

            <div className="fm-pm-section-heading">

              <div className="fm-pm-icon">
                <Activity size={23} />
              </div>

              <div>
                <h2>Head measurement</h2>

                <p>Head circumference (HC)</p>
              </div>

            </div>

            {canModify &&
              canRetryAnalysis(
                selectedImage
              ) && (
                <button
                  type="button"
                  className="fm-pm-secondary"
                  disabled={actionsDisabled}
                  onClick={retryAnalysis}
                >
                  <RefreshCw size={17} />

                  {selectedImage.analysis_status
                    === "pending"
                      ? "Start Analysis"
                      : "Retry Analysis"}
                </button>
              )}

          </div>


          <div className="fm-exam-metrics-grid">

            <div className="fm-exam-metric">

              <Ruler size={23} />

              <small>
                Head Circumference (HC)
              </small>

              <strong>
                {measurementAvailable
                  ? formatHC(
                      selectedImage.hc_mm
                    )
                  : "Not Available"}
              </strong>

              <span>AI Measurement</span>

            </div>


            <div className="fm-exam-metric">

              <Activity size={23} />

              <small>Analysis Status</small>

              <strong className="fm-clinical-status">
                {getAnalysisStatusLabel(
                  selectedImage.analysis_status, selectedImage.technical_quality
                )}
              </strong>

              <span>
                {measurementAvailable
                  ? "Measurement generated"
                  : "No measurement recorded"}
              </span>

            </div>



          </div>


          <div className="fm-clinical-guidance"><strong>{measurementAvailable?'Measurement available':'Measurement unavailable'}</strong><p>{measurementAvailable?'Inspect the AI outline and confirm independently.':'Inspect the original image. Repeat the scan or obtain an independent measurement if appropriate.'}</p><dl><dt>Physical scale</dt><dd>{selectedImage.pixel_size_mm&&selectedImage.calibration_source?'Verified scale source recorded':'Unavailable'}</dd></dl><MeasurementQuality quality={selectedImage.technical_quality} band={selectedImage.reference_error_band} hc={selectedImage.hc_mm}/>{session?.role === "clinician" && session.permissions.includes("reviews.write") ? <a className="fm-primary-button" href="#fm-clinician-review">Verify measurement</a> : <a href="#fm-clinician-review">View review status</a>}</div><details><summary>Measurement provenance</summary><p>Model: {selectedImage.model_code ?? "Not recorded"}</p><div className="fm-exam-result-information">

            <div>
              <span>Measurement Scale</span>

              <strong>
                {formatMeasurementScale(
                  selectedImage.pixel_size_mm
                )}
              </strong>
            </div>

            <div>
              <span>Scale Source</span>

              <strong>
                {selectedImage.calibration_source
                  === "HC18_REFERENCE"
                    ? "HC18 reference scale"
                    : formatCalibrationSource(selectedImage.calibration_source)}
              </strong>
            </div>

          </div>


          </details>
          {selectedImage.analysis_status ===
            "scale_unavailable" && (

            <div className="fm-pm-warning">

              <AlertTriangle size={21} />

              <div>
                <strong>
                  Measurement Scale Unavailable
                </strong>

                <p>
                  The original ultrasound is saved.
                  Use an original supported calibrated export. Ruler confirmation is available for PNG/JPEG only in this version. The system does not guess millimetres.
                </p>
              </div>

            </div>

          )}


          {selectedImage.mime_type !== "application/dicom" && canCalibrate && canModify && !busy && !processing && ["scale_unavailable","failed"].includes(selectedImage.analysis_status) && <RulerCalibration key={`${selectedImage.id}:${selectedImage.updated_at}`} scanId={record.id} image={selectedImage} onComplete={async image=>{notifyAnalysis(image);await refreshRecord(image.id)}}/>}

          {selectedImage.analysis_status ===
            "failed" && (

            <div className="fm-pm-warning">

              <AlertTriangle size={21} />

              <div>
                <strong>
                  {selectedImage.technical_quality?.dual_check?.status === "withheld" ? "Measurement Withheld" : "Analysis Unsuccessful"}
                </strong>

                <p>
                  A usable measurement could
                  not be generated.
                </p>
              </div>

            </div>

          )}


          {measurementAvailable && (
            <p className="fm-pm-description">
              AI-assisted measurement for research; not for diagnosis.
            </p>
          )}

        </section>
      )}


      {selectedImage && <ExaminationReview key={`${selectedImage.id}:${selectedImage.updated_at}`} examinationId={record.id} image={selectedImage} canModify={canModify && !busy} onSaved={()=>setReportRevision(x=>x+1)} />}
      </div>
      </div>

      {onCompare && <section className="fm-pm-card fm-product-context-actions"><div><h2>Previous measurements</h2><p className="fm-pm-description">Compare AI measurements for the same pregnancy and baby.</p></div><button className="fm-pm-secondary" disabled={busy} onClick={openComparison}><History size={17}/> Compare scans</button></section>}
      {showReport && <div ref={reportRef} className="fm-product-report-stack"><ExaminationReport key={`${record.id}:${reportRevision}`} examination={record}/><ReportVersions scanId={record.id} canFinalize={canModify&&!busy&&!processing}/></div>}

      {/* Archive confirmation */}

      {confirmation && (
        <div className="fm-pm-modal-backdrop">

          <section
            className="fm-pm-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="scan-confirm-title"
          >

            <div className="fm-pm-confirm-icon">
              <AlertTriangle size={28} />
            </div>

            <h2 id="scan-confirm-title">

              {confirmation === "archive"
                ? "Archive Scan?"
                : "Restore Scan?"}

            </h2>

            <p>
              {confirmation === "archive"
                ? "The scan and its saved images will be retained in archived records."
                : "The scan will return to the active scan list."}
            </p>

            <strong>
              {record.patient.full_name}
            </strong>

            <p>{record.study_code}</p>

            <div className="fm-pm-actions">

              <button
                type="button"
                className="fm-pm-secondary"
                disabled={busy}
                autoFocus
                onClick={() =>
                  setConfirmation(null)
                }
              >
                Cancel
              </button>

              <button
                type="button"
                className="fm-primary-button"
                disabled={actionsDisabled}
                onClick={
                  confirmStatusChange
                }
              >
                Confirm
              </button>

            </div>

          </section>

        </div>
      )}

    </div>
  );
}
