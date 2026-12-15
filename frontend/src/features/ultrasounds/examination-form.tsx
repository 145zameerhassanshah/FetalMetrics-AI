"use client";

import {
  useEffect,
  useState,
  useRef,
  type FormEvent,
} from "react";

import {
  Search,
  UserRound,
  Baby,
  CalendarDays,
  UploadCloud,
  ScanLine,
  LoaderCircle,
  X,
  ImageIcon,
  AlertTriangle,
  CheckCircle2,
} from "lucide-react";

import { toast } from "@/services/toast";

import {
  patientsApi,
  type Patient,
  type Pregnancy,
} from "@/features/patients/patient.service";

import { examinationApi } from "./examination.service";

import type {
  ExaminationDetail,
} from "./examination.types";

import {
  todayDate,
  formatExaminationDate,
  formatFileSize,
  validateUltrasoundFile,
  errorText,
} from "./examination.utils";


interface ExaminationFormProps {
  patientId?: string;
  onSaved: (
    examination: ExaminationDetail
  ) => void | Promise<void>;
  onCancel: () => void;
}


export function ExaminationForm({
  patientId,
  onSaved,
  onCancel,
}: ExaminationFormProps) {

  const [query, setQuery] = useState("");

  const [patients, setPatients] =
    useState<Patient[]>([]);

  const [patientLoading, setPatientLoading] =
    useState(false);

  const [patientSelected, setPatientSelected] =
    useState<Patient | null>(null);

  const [pregnancies, setPregnancies] =
    useState<Pregnancy[]>([]);

  const [pregnancyId, setPregnancyId] =
    useState("");

  const [fetusId, setFetusId] =
    useState("");

  const [examinationDate, setExaminationDate] =
    useState(todayDate());

  const [laboratoryName, setLaboratoryName] =
    useState("");

  const [file, setFile] =
    useState<File | null>(null);

  const [preview, setPreview] =
    useState("");

  const [busy, setBusy] =
    useState(false);

  const [loadingDetails, setLoadingDetails] =
    useState(false);

  const [error, setError] =
    useState("");

  const [stage, setStage] =
    useState("");

  const [savedExamination, setSavedExamination] =
    useState<ExaminationDetail | null>(null);

  const [dragging, setDragging] =
    useState(false);

  const fileInput =
    useRef<HTMLInputElement | null>(null);

  const lock = useRef(false);

  const selectionVersion = useRef(0);

  const activePregnancy = pregnancies.find(
    (item) => item.id === pregnancyId
  );

  const fetuses =
    activePregnancy?.fetuses ?? [];

  const selectedFetus = fetuses.find(
    (item) => item.id === fetusId
  );

  const detailsLocked =
    busy || Boolean(savedExamination);


  // Search active patients

  useEffect(() => {

    if (patientSelected || savedExamination) {
      setPatients([]);
      setPatientLoading(false);
      return;
    }

    let current = true;

    setPatientLoading(true);
    setError("");

    const timer = setTimeout(() => {

      patientsApi
        .list(query, false, 0)
        .then((result) => {

          if (!current) return;

          setPatients(result.patients);

        })
        .catch((err) => {

          if (!current) return;

          setPatients([]);
          setError(errorText(err));

        })
        .finally(() => {

          if (current) {
            setPatientLoading(false);
          }

        });

    }, 250);

    return () => {
      current = false;
      clearTimeout(timer);
    };

  }, [query, patientSelected, savedExamination]);


  // Automatically load a patient
  // when opened from Patient Profile.

  useEffect(() => {

    if (!patientId) return;

    let current = true;

    const version = ++selectionVersion.current;

    setLoadingDetails(true);
    setError("");

    patientsApi
      .detail(patientId)
      .then((result) => {

        if (
          !current ||
          version !== selectionVersion.current
        ) return;

        if (result.patient.status !== "active") {
          throw new Error(
            "An active patient is required."
          );
        }

        applyPatient(
          result.patient,
          result.pregnancies
        );

      })
      .catch((err) => {

        if (
          current &&
          version === selectionVersion.current
        ) {
          setError(errorText(err));
        }

      })
      .finally(() => {

        if (
          current &&
          version === selectionVersion.current
        ) {
          setLoadingDetails(false);
        }

      });

    return () => {
      current = false;
    };

  }, [patientId]);


  // Generate and release image preview

  useEffect(() => {

    if (!file) {
      setPreview("");
      return;
    }

    const url = URL.createObjectURL(file);

    setPreview(url);

    return () => {
      URL.revokeObjectURL(url);
    };

  }, [file]);


  // Populate patient and pregnancy details

  function applyPatient(
    patient: Patient,
    records: Pregnancy[]
  ) {

    setPatientSelected(patient);
    setPatients([]);
    setQuery("");

    const active = records.filter(
      (item) => item.status === "active"
    );

    setPregnancies(active);

    const pregnancy =
      active.length === 1
        ? active[0]
        : null;

    setPregnancyId(
      pregnancy?.id ?? ""
    );

    setFetusId(
      pregnancy?.fetuses.length === 1
        ? pregnancy.fetuses[0].id
        : ""
    );
  }


  // Select patient

  async function selectPatient(
    patient: Patient
  ) {

    if (detailsLocked || loadingDetails) return;

    const version = ++selectionVersion.current;

    setLoadingDetails(true);
    setError("");

    try {

      const result =
        await patientsApi.detail(patient.id);

      if (
        version !== selectionVersion.current
      ) return;

      if (result.patient.status !== "active") {
        throw new Error(
          "An active patient is required."
        );
      }

      applyPatient(
        result.patient,
        result.pregnancies
      );

    } catch (err) {

      if (
        version === selectionVersion.current
      ) {
        setError(errorText(err));
      }

    } finally {

      if (
        version === selectionVersion.current
      ) {
        setLoadingDetails(false);
      }

    }
  }


  // Change patient

  function clearPatient() {

    if (detailsLocked) return;

    selectionVersion.current += 1;

    setPatientSelected(null);
    setPregnancies([]);
    setPregnancyId("");
    setFetusId("");
    setQuery("");
    setError("");
    setLoadingDetails(false);
  }


  // Select pregnancy

  function selectPregnancy(id: string) {

    if (detailsLocked) return;

    setPregnancyId(id);

    const pregnancy = pregnancies.find(
      (item) => item.id === id
    );

    setFetusId(
      pregnancy?.fetuses.length === 1
        ? pregnancy.fetuses[0].id
        : ""
    );
  }


  // Validate selected ultrasound image

  function selectFile(
    selected: File | undefined
  ) {

    if (!selected || busy) return;

    const validation =
      validateUltrasoundFile(selected);

    if (validation) {

      toast.error(
        "Invalid ultrasound image",
        validation
      );

      return;
    }

    setError("");
    setFile(selected);
  }


  function removeFile() {

    if (busy) return;

    setFile(null);

    if (fileInput.current) {
      fileInput.current.value = "";
    }
  }


  // Register examination and upload image

  async function submit(
    event: FormEvent<HTMLFormElement>
  ) {

    event.preventDefault();

    if (lock.current) return;

    if (
      !patientSelected ||
      !activePregnancy ||
      !selectedFetus
    ) {

      toast.error(
        "Select patient, pregnancy and baby."
      );

      return;
    }

    if (!examinationDate) {

      toast.error(
        "Examination date is required."
      );

      return;
    }

    if (examinationDate > todayDate()) {

      toast.error(
        "Invalid examination date."
      );

      return;
    }

    if (!file) {

      toast.error(
        "Select an ultrasound image."
      );

      return;
    }

    const validation =
      validateUltrasoundFile(file);

    if (validation) {

      toast.error(
        "Invalid image",
        validation
      );

      return;
    }

    lock.current = true;

    setBusy(true);
    setError("");

    let examination = savedExamination;

    try {

      // Reuse saved examination if an
      // earlier upload attempt failed.

      if (!examination) {

        setStage("Registering examination...");

        examination =
          await examinationApi.create({

            patient_id:
              patientSelected.id,

            pregnancy_id:
              activePregnancy.id,

            fetus_id:
              selectedFetus.id,

            examination_date:
              examinationDate,

            laboratory_name:
              laboratoryName.trim() || null,

          });

        setSavedExamination(examination);
      }

      // Check saved images before uploading.
      // Avoid creating duplicates after a
      // partially completed request.

      const current =
        await examinationApi.detail(
          examination.id
        );

      if (current.images.length > 0) {

        toast.success(
          "Examination record recovered",
          "Review the saved ultrasound images."
        );

        await onSaved(current);

        return;
      }

      setStage("Uploading and analyzing ultrasound...");

      const result =
        await examinationApi.analyzeAutomatic(
          examination.id,
          file
        );

      const updated =
        await examinationApi.detail(
          examination.id
        );

      switch (result.image.analysis_status) {

        case "completed":

          toast.success(
            "Measurement generated",
            "Review the experimental measurement."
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
            "The original ultrasound has been saved."
          );

          break;

        default:

          toast.success(
            "Ultrasound saved"
          );
      }

      await onSaved(updated);

    } catch (err) {

      setError(
        examination
          ? "The examination is saved. " +
            errorText(err)
          : errorText(err)
      );

      toast.error(
        "Unable to complete examination",
        errorText(err)
      );

    } finally {

      lock.current = false;

      setBusy(false);
      setStage("");
    }
  }


  // Open saved record without uploading again

  async function openSavedRecord() {

    if (!savedExamination || lock.current) {
      return;
    }

    lock.current = true;
    setBusy(true);

    try {

      const record =
        await examinationApi.detail(
          savedExamination.id
        );

      await onSaved(record);

    } catch (err) {

      toast.error(
        "Unable to open examination",
        errorText(err)
      );

    } finally {

      lock.current = false;
      setBusy(false);
    }
  }


  const ready = Boolean(

    patientSelected &&

    activePregnancy &&

    selectedFetus &&

    examinationDate &&

    file

  );


  return (

    <section className="fm-pm-card fm-exam-form">

      {/* Form heading */}

      <div className="fm-pm-heading">

        <div className="fm-pm-section-heading">

          <div className="fm-pm-icon">
            <ScanLine size={23} />
          </div>

          <div>
            <h2>New Ultrasound</h2>
            <p>Scan Details</p>
          </div>

        </div>

        <button
          type="button"
          className="fm-pm-icon-button"
          disabled={busy}
          onClick={onCancel}
          aria-label="Close examination form"
        >
          <X size={21} />
        </button>

      </div>


      <form onSubmit={submit}>

        {/* Error state */}

        {error && (

          <div
            className="fm-pm-warning"
            role="alert"
          >

            <AlertTriangle size={21} />

            <div>
              <strong>Unable to complete request</strong>
              <p>{error}</p>
            </div>

          </div>

        )}


        {/* Saved examination recovery */}

        {savedExamination && (

          <div className="fm-exam-saved">

            <CheckCircle2 size={21} />

            <div>
              <strong>
                Scan Registered
              </strong>

              <p>
                {savedExamination.study_code}
              </p>
            </div>

            <button
              type="button"
              className="fm-pm-secondary"
              disabled={busy}
              onClick={openSavedRecord}
            >
              Open Record
            </button>

          </div>

        )}


        {/* Patient selection */}

        <div className="fm-exam-section">

          <h3>Patient Information</h3>

          {!patientSelected ? (

            <div className="fm-exam-patient-picker">

              <div className="fm-pm-search">

                <Search size={18} />

                <input
                  type="search"
                  placeholder="Search patient name, ID or phone"
                  aria-label="Search patients"
                  value={query}
                  maxLength={150}
                  disabled={
                    detailsLocked ||
                    loadingDetails
                  }
                  onChange={(event) =>
                    setQuery(event.target.value)
                  }
                />

              </div>

              {patientLoading || loadingDetails ? (

                <div className="fm-pm-empty">

                  <LoaderCircle
                    size={25}
                    className="fm-spin"
                  />

                  <p>Loading patients...</p>

                </div>

              ) : patients.length ? (

                <div className="fm-exam-patient-list">

                  {patients.map((patient) => (

                    <button
                      type="button"
                      key={patient.id}
                      className="fm-exam-patient-option"
                      disabled={
                        detailsLocked ||
                        loadingDetails
                      }
                      onClick={() =>
                        void selectPatient(patient)
                      }
                    >

                      <span className="fm-pm-small-avatar">
                        <UserRound size={19} />
                      </span>

                      <div>
                        <strong>
                          {patient.full_name}
                        </strong>

                        <small>
                          {patient.patient_code}
                        </small>
                      </div>

                    </button>

                  ))}

                </div>

              ) : (

                <div className="fm-pm-empty">

                  <UserRound size={28} />

                  <p>No matching patients</p>

                </div>

              )}

            </div>

          ) : (

            <div className="fm-exam-selected-patient">

              <div className="fm-pm-avatar">

                <UserRound size={25} />

              </div>

              <div className="fm-exam-patient-info">

                <strong>
                  {patientSelected.full_name}
                </strong>

                <small>
                  {patientSelected.patient_code}
                </small>

                <small>
                  DOB:{" "}
                  {formatExaminationDate(
                    patientSelected.date_of_birth
                  )}
                </small>

              </div>

              <button
                type="button"
                className="fm-pm-secondary"
                disabled={detailsLocked}
                onClick={clearPatient}
              >
                Change Patient
              </button>

            </div>

          )}

        </div>


        {/* Pregnancy and examination fields */}

        {patientSelected && (

          <div className="fm-exam-section">

            <h3>Pregnancy & Examination</h3>

            {!pregnancies.length && (

              <div className="fm-pm-warning">

                <AlertTriangle size={20} />

                <div>
                  <strong>
                    No Active Pregnancy
                  </strong>

                  <p>
                    Add or restore the appropriate
                    pregnancy record in Patient Profile.
                  </p>
                </div>

              </div>

            )}

            <div className="fm-pm-form-grid">

              <label>

                Pregnancy

                <select
                  required
                  value={pregnancyId}
                  disabled={detailsLocked}
                  onChange={(event) =>
                    selectPregnancy(
                      event.target.value
                    )
                  }
                >

                  <option value="">
                    Select pregnancy
                  </option>

                  {pregnancies.map((pregnancy) => (

                    <option
                      key={pregnancy.id}
                      value={pregnancy.id}
                    >
                      Pregnancy{" "}
                      {String(
                        pregnancy.pregnancy_number
                      ).padStart(2, "0")}
                    </option>

                  ))}

                </select>

              </label>


              <label>

                Baby

                <select
                  required
                  value={fetusId}
                  disabled={
                    detailsLocked ||
                    !activePregnancy
                  }
                  onChange={(event) =>
                    setFetusId(
                      event.target.value
                    )
                  }
                >

                  <option value="">
                    Select baby
                  </option>

                  {fetuses.map((fetus) => (

                    <option
                      key={fetus.id}
                      value={fetus.id}
                    >
                      {fetus.label}
                    </option>

                  ))}

                </select>

              </label>


              <label>

                Scan Date

                <input
                  type="date"
                  required
                  max={todayDate()}
                  value={examinationDate}
                  disabled={detailsLocked}
                  onChange={(event) =>
                    setExaminationDate(
                      event.target.value
                    )
                  }
                />

              </label>


              <label>

                Laboratory / Hospital

                <input
                  type="text"
                  maxLength={150}
                  placeholder="Enter name (optional)"
                  value={laboratoryName}
                  disabled={detailsLocked}
                  onChange={(event) =>
                    setLaboratoryName(
                      event.target.value
                    )
                  }
                />

              </label>

            </div>


            {activePregnancy &&
              !fetuses.length && (

                <div className="fm-pm-warning">

                  <Baby size={21} />

                  <div>
                    <strong>
                      Baby Records Required
                    </strong>

                    <p>
                      A clinician must confirm the
                      baby count in Patient Profile.
                    </p>
                  </div>

                </div>

            )}


            {activePregnancy && (

              <div className="fm-exam-pregnancy-summary">

                <CalendarDays size={19} />

                <div>

                  <small>Estimated Due Date</small>

                  <strong>
                    {formatExaminationDate(
                      activePregnancy.estimated_due_date
                    )}
                  </strong>

                </div>

              </div>

            )}

          </div>

        )}


        {/* Ultrasound upload */}

        <div className="fm-exam-section">

          <h3>Ultrasound Image</h3>

          <input
            ref={fileInput}
            type="file"
            accept=".png,.jpg,.jpeg,.dcm,.dicom,image/png,image/jpeg,application/dicom"
            hidden
            disabled={busy}
            onChange={(event) => {

              selectFile(
                event.target.files?.[0]
              );

              event.target.value = "";

            }}
          />


          {!file ? (

            <button
              type="button"
              className="fm-exam-upload-zone"
              data-dragging={dragging}
              disabled={busy}
              onClick={() =>
                fileInput.current?.click()
              }
              onDragOver={(event) => {

                event.preventDefault();

                if (!busy) {
                  setDragging(true);
                }

              }}
              onDragLeave={() =>
                setDragging(false)
              }
              onDrop={(event) => {

                event.preventDefault();

                setDragging(false);

                if (!busy) {
                  selectFile(
                    event.dataTransfer.files[0]
                  );
                }

              }}
            >

              <UploadCloud size={38} />

              <strong>
                Upload Ultrasound Image
              </strong>

              <span>
                Click to browse or drag and drop
              </span>

              <small>
                PNG, JPEG or supported DICOM · Maximum 10 MB
              </small>

            </button>

          ) : (

            <div className="fm-exam-upload-preview">

              {preview && (

                <img
                  className="fm-exam-preview-image"
                  src={preview}
                  alt="Selected ultrasound preview"
                />

              )}

              <div className="fm-exam-file-info">

                <ImageIcon size={22} />

                <div>

                  <strong>{file.name}</strong>

                  <small>
                    {formatFileSize(file.size)}
                  </small>

                </div>

                <button
                  type="button"
                  className="fm-pm-icon-button"
                  disabled={busy}
                  onClick={removeFile}
                  aria-label="Remove selected image"
                >
                  <X size={19} />
                </button>

              </div>

            </div>

          )}

        </div>


        {/* Progress and actions */}

        {busy && (

          <div
            className="fm-exam-processing"
            role="status"
          >

            <LoaderCircle
              size={22}
              className="fm-spin"
            />

            <span>
              {stage || "Processing request..."}
            </span>

          </div>

        )}


        <div className="fm-pm-actions">

          <button
            type="button"
            className="fm-pm-secondary"
            disabled={busy}
            onClick={onCancel}
          >
            Cancel
          </button>

          <button
            type="submit"
            className="fm-primary-button"
            disabled={
              busy ||
              loadingDetails ||
              !ready
            }
          >

            {busy ? (

              <LoaderCircle
                size={18}
                className="fm-spin"
              />

            ) : (

              <ScanLine size={18} />

            )}

            {busy
              ? "Processing..."
              : savedExamination
                ? "Retry Upload"
                : "Save & Analyze Ultrasound"}

          </button>

        </div>

      </form>

    </section>
  );
}
