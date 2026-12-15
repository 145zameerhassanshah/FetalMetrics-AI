"use client";

import {
  useEffect,
  useState,
  useRef,
  type FormEvent,
} from "react";

import {
  UsersRound,
  UserRound,
  UserPlus,
  Search,
  Plus,
  ArrowLeft,
  LoaderCircle,
  Archive,
  ArchiveRestore,
  Save,
  RefreshCw,
  Pencil,
  CalendarDays,
  Phone,
  Mail,
  MapPin,
  FileText,
  Activity,
  ChevronLeft,
  ChevronRight,
  Eye,
  AlertTriangle,
  X,
  Baby,
  ScanLine,
} from "lucide-react";

import { useSession } from "@/features/auth/session-gate";
import { toast } from "@/services/toast";

import {
  patientsApi,
  type Patient,
  type PatientInput,
  type Pregnancy,
  type PregnancyInput,
} from "./patient.service";

import { PregnancyForm } from "./pregnancy-form";
import { PregnancyOverview } from "./pregnancy-overview";
import { FetusConfirmation } from "./fetus-confirmation";
import { PatientScanHistory } from "./patient-scan-history";

import {
  todayDate,
  formatMedicalDate,
  getGestationalAgeLabel,
  getPregnancyTypeLabel,
  getDatingStatusLabel,
} from "./pregnancy.utils";


const PAGE_SIZE = 50;


const emptyPatient: PatientInput = {
  full_name: "",
  date_of_birth: null,
  phone: null,
  email: null,
  address: null,
  notes: null,
};


const fields = [
  {
    key: "full_name",
    label: "Full Name",
    type: "text",
    max: 150,
    placeholder: "Enter patient's full name",
  },
  {
    key: "date_of_birth",
    label: "Date of Birth",
    type: "date",
  },
  {
    key: "phone",
    label: "Phone Number",
    type: "tel",
    max: 30,
    placeholder: "Enter contact number",
  },
  {
    key: "email",
    label: "Email Address",
    type: "email",
    max: 254,
    placeholder: "Enter email address",
  },
  {
    key: "address",
    label: "Address",
    type: "text",
    max: 500,
    placeholder: "Enter residential address",
  },
] as const;


type ProfileTab =
  | "overview"
  | "pregnancies"
  | "scans";


type Confirmation =
  | { action: "archive" }
  | { action: "restore" }
  | {
      action: "close";
      pregnancyId: string;
    };


type PregnancyEditor =
  | { mode: "create" }
  | {
      mode: "edit";
      pregnancy: Pregnancy;
    };


function errorText(error: unknown) {

  return error instanceof Error
    ? error.message
    : "Something went wrong. Please try again.";

}


function getInitials(name: string) {

  return name
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase();

}


function StatusLabel({
  status,
}: {
  status: string;
}) {

  return (

    <span
      className="fm-pm-status"
      data-status={status}
    >
      {status}
    </span>

  );

}


export function PatientWorkspace() {

  const session = useSession();

  const canManage=!!session?.permissions.includes("patients.write");
  const isClinician =
    session?.role === "clinician" && canManage;

  const canAccess = !!session?.permissions.includes("clinical.read");


  // ===================================================
  // PATIENT LISTING
  // ===================================================

  const [rows, setRows] =
    useState<Patient[]>([]);

  const [total, setTotal] =
    useState(0);

  const [query, setQuery] =
    useState("");

  const [archived, setArchived] =
    useState(false);

  const [offset, setOffset] =
    useState(0);

  const [revision, setRevision] =
    useState(0);


  // ===================================================
  // APPLICATION STATE
  // ===================================================

  const [loading, setLoading] =
    useState(true);

  const [busy, setBusy] =
    useState(false);

  const [error, setError] =
    useState("");

  const lock = useRef(false);


  // ===================================================
  // PATIENT PROFILE
  // ===================================================

  const [selected, setSelected] =
    useState<Patient | null>(null);

  const [pregnancies, setPregnancies] =
    useState<Pregnancy[]>([]);

  const [tab, setTab] =
    useState<ProfileTab>("overview");

  const [profileError, setProfileError] =
    useState("");


  // ===================================================
  // PATIENT REGISTRATION AND EDITING
  // ===================================================

  const [form, setForm] =
    useState<PatientInput | null>(null);

  const [editing, setEditing] =
    useState<string | undefined>();

  const [
    duplicateWarning,
    setDuplicateWarning,
  ] = useState(false);


  // ===================================================
  // PREGNANCY MANAGEMENT
  // ===================================================

  const [
    pregnancyEditor,
    setPregnancyEditor,
  ] = useState<PregnancyEditor | null>(null);

  const [
    fetusConfirmation,
    setFetusConfirmation,
  ] = useState<Pregnancy | null>(null);


  // ===================================================
  // CONFIRMATION DIALOG
  // ===================================================

  const [
    confirmation,
    setConfirmation,
  ] = useState<Confirmation | null>(null);


  // ===================================================
  // LOAD PATIENTS
  // ===================================================

  useEffect(() => {

    if (!canAccess) {

      setRows([]);
      setTotal(0);
      setSelected(null);
      setPregnancies([]);
      setForm(null);
      setPregnancyEditor(null);
      setFetusConfirmation(null);
      setConfirmation(null);

      return;

    }

    let current = true;

    setLoading(true);
    setError("");

    const timer = setTimeout(() => {

      patientsApi
        .list(query, archived, offset)

        .then((result) => {

          if (!current) return;

          setRows(result.patients);
          setTotal(result.total);

          if (
            offset > 0 &&
            result.patients.length === 0
          ) {

            setOffset(
              Math.max(
                0,
                offset - PAGE_SIZE
              )
            );

          }

        })

        .catch((err) => {

          if (!current) return;

          setRows([]);
          setTotal(0);
          setError(errorText(err));

        })

        .finally(() => {

          if (current) {
            setLoading(false);
          }

        });

    }, 250);

    return () => {

      current = false;
      clearTimeout(timer);

    };

  }, [
    query,
    archived,
    offset,
    revision,
    canAccess,
  ]);


  // ===================================================
  // SHARED OPERATIONS
  // ===================================================

  function refresh() {

    setRevision(
      (value) => value + 1
    );

  }


  async function runAction<T>(
    action: () => Promise<T>
  ): Promise<T> {

    if (lock.current) {

      throw new Error(
        "Another operation is in progress."
      );

    }

    lock.current = true;

    setBusy(true);

    try {

      return await action();

    } finally {

      lock.current = false;
      setBusy(false);

    }

  }


  function task(
    action: () => Promise<void>
  ) {

    if (lock.current) return;

    void runAction(action).catch(
      (err) => {

        toast.error(
          "Unable to complete request",
          errorText(err)
        );

      }
    );

  }


  function resetEditors() {

    setForm(null);
    setEditing(undefined);
    setDuplicateWarning(false);
    setPregnancyEditor(null);
    setFetusConfirmation(null);
    setConfirmation(null);

  }


  // ===================================================
  // PATIENT PROFILE
  // ===================================================

  async function openPatient(
    id: string,
    nextTab: ProfileTab = "overview"
  ) {

    const result =
      await patientsApi.detail(id);

    setSelected(result.patient);

    setPregnancies(
      result.pregnancies
    );

    setProfileError("");

    setTab(nextTab);

    resetEditors();

  }


  async function refreshProfile(
    id: string
  ) {

    try {

      const result =
        await patientsApi.detail(id);

      setSelected(
        result.patient
      );

      setPregnancies(
        result.pregnancies
      );

      setProfileError("");

    } catch (err) {

      setProfileError(
        errorText(err)
      );

      toast.error(
        "Unable to refresh patient profile",
        errorText(err)
      );

    }

  }


  function backToPatients() {

    if (busy) return;

    setSelected(null);
    setPregnancies([]);
    setProfileError("");
    setTab("overview");

    resetEditors();
    refresh();

  }


  function changeTab(
    nextTab: ProfileTab
  ) {

    if (busy) return;

    setTab(nextTab);

    setPregnancyEditor(null);
    setFetusConfirmation(null);
    setConfirmation(null);

  }


  // ===================================================
  // PATIENT FORM
  // ===================================================

  function startPatientForm(
    patient?: Patient
  ) {

    if (busy) return;

    setEditing(patient?.id);

    setForm(

      patient

        ? {
            full_name: patient.full_name,
            date_of_birth: patient.date_of_birth,
            phone: patient.phone,
            email: patient.email,
            address: patient.address,
            notes: patient.notes,
          }

        : { ...emptyPatient }

    );

    setDuplicateWarning(false);
    setPregnancyEditor(null);
    setFetusConfirmation(null);
    setConfirmation(null);

  }


  function changeField(
    key: keyof PatientInput,
    value: string
  ) {

    setForm((current) =>

      current

        ? {
            ...current,
            [key]:
              key === "full_name"
                ? value
                : value || null,
          }

        : current

    );

    setDuplicateWarning(false);

  }


  function savePatient(
    event?: FormEvent,
    confirmDuplicate = false
  ) {

    event?.preventDefault();

    if (
      !form ||
      busy ||
      (
        duplicateWarning &&
        !confirmDuplicate
      )
    ) return;


    const data: PatientInput = {

      full_name: form.full_name.trim(),

      date_of_birth:
        form.date_of_birth,

      phone:
        form.phone?.trim() || null,

      email:
        form.email?.trim() || null,

      address:
        form.address?.trim() || null,

      notes:
        form.notes?.trim() || null,

    };


    if (data.full_name.length < 2) {

      toast.error(
        "Patient name required",
        "Enter the patient's full name."
      );

      return;

    }


    if (
      data.date_of_birth &&
      data.date_of_birth > todayDate()
    ) {

      toast.error(
        "Invalid date of birth"
      );

      return;

    }


    task(async () => {

      let saved: Patient;

      try {

        saved = await patientsApi.save(
          data,
          editing,
          confirmDuplicate
        );

      } catch (err) {

        if (
          !editing &&
          errorText(err).includes(
            "A possible matching patient"
          )
        ) {

          setDuplicateWarning(true);

          return;

        }

        throw err;

      }


      toast.success(

        editing

          ? "Patient updated"

          : "Patient registered",

        "The patient record has been saved."

      );

      resetEditors();

      refresh();

      setSelected(saved);
      setPregnancies([]);
      setTab("overview");

      await refreshProfile(saved.id);

    });

  }


  // ===================================================
  // PREGNANCY FORM
  // ===================================================

  function startNewPregnancy() {

    if (
      busy ||
      profileError ||
      !canAccess ||
      !selected ||
      selected.status !== "active"
    ) return;

    if (pregnancies.some((item) => item.status === "active")) {
      toast.error(
        "Active pregnancy exists",
        isClinician
          ? "Close the current pregnancy before registering a new one."
          : "A clinician must close the current pregnancy first."
      );
      return;
    }

    setTab("pregnancies");

    setPregnancyEditor({
      mode: "create",
    });

    setFetusConfirmation(null);
    setConfirmation(null);

  }


  function editPregnancy(
    pregnancy: Pregnancy
  ) {

    if (
      busy ||
      profileError ||
      !canAccess ||
      selected?.status !== "active" ||
      pregnancy.status !== "active"
    ) return;

    setTab("pregnancies");

    setPregnancyEditor({
      mode: "edit",
      pregnancy,
    });

    setFetusConfirmation(null);
    setConfirmation(null);

  }


  async function savePregnancy(
    payload: PregnancyInput
  ) {

    if (
      !selected ||
      !pregnancyEditor ||
      !canAccess ||
      selected.status !== "active" ||
      profileError
    ) {

      throw new Error(
        "An active patient record is required."
      );

    }

    const patientId = selected.id;

    const editor = pregnancyEditor;

    await runAction(async () => {

      let result: Pregnancy;

      if (editor.mode === "edit") {

        // fetus_count is only accepted during
        // registration or separate confirmation.

        const {
          fetus_count: ignoredFetusCount,
          ...datingPayload
        } = payload;

        void ignoredFetusCount;

        result =
          await patientsApi.updatePregnancy(
            patientId,
            editor.pregnancy.id,
            datingPayload
          );

      } else {

        result =
          await patientsApi.pregnancy(
            patientId,
            payload
          );

      }


      setPregnancies((current) => {

        const remaining =
          current.filter(
            (item) => item.id !== result.id
          );

        return [
          result,
          ...remaining,
        ].sort(
          (a, b) =>
            b.pregnancy_number -
            a.pregnancy_number
        );

      });


      setPregnancyEditor(null);
      setFetusConfirmation(null);
      setTab("pregnancies");

      toast.success(

        editor.mode === "edit"

          ? "Pregnancy record updated"

          : "Pregnancy record created"

      );

      refresh();

      await refreshProfile(patientId);

    });

  }


  // ===================================================
  // BABY COUNT CONFIRMATION
  // ===================================================

  function startFetusConfirmation(
    pregnancy: Pregnancy
  ) {

    if (
      busy ||
      profileError ||
      !isClinician ||
      selected?.status !== "active" ||
      pregnancy.status !== "active" ||
      pregnancy.fetuses.length > 0
    ) return;

    setPregnancyEditor(null);

    setFetusConfirmation(pregnancy);

    setConfirmation(null);

  }


  async function confirmFetusCount(
    count: number
  ) {

    if (
      !selected ||
      !fetusConfirmation ||
      !isClinician ||
      selected.status !== "active" ||
      profileError
    ) {

      throw new Error(
        "Baby count confirmation is unavailable."
      );

    }

    const patientId = selected.id;

    const pregnancyId =
      fetusConfirmation.id;


    await runAction(async () => {

      const updated =
        await patientsApi.confirmFetuses(
          patientId,
          pregnancyId,
          count
        );


      setPregnancies((current) =>

        current.map((item) =>

          item.id === updated.id

            ? updated

            : item

        )

      );


      setFetusConfirmation(null);

      toast.success(
        "Baby records created",
        `${count} individual ${
          count === 1 ? "record" : "records"
        } registered.`
      );

      await refreshProfile(patientId);

    });

  }


  // ===================================================
  // ARCHIVE, RESTORE AND CLOSE
  // ===================================================

  function confirmAction() {

    if (
      !selected ||
      !confirmation ||
      profileError
    ) return;


    const patientId = selected.id;

    const action = confirmation;


    task(async () => {

      if (action.action === "archive") {

        await patientsApi.archive(
          patientId
        );

        setSelected((current) =>

          current

            ? {
                ...current,
                status: "archived",
              }

            : current

        );

        toast.success(
          "Patient archived",
          "Existing records have been retained."
        );

      }


      if (action.action === "restore") {

        await patientsApi.restore(
          patientId
        );

        setSelected((current) =>

          current

            ? {
                ...current,
                status: "active",
              }

            : current

        );

        toast.success(
          "Patient restored"
        );

      }


      if (action.action === "close") {

        if (!isClinician) {

          throw new Error(
            "Only a clinician can close pregnancy records."
          );

        }

        await patientsApi.close(
          patientId,
          action.pregnancyId
        );

        setPregnancies((current) =>

          current.map((item) =>

            item.id === action.pregnancyId

              ? {
                  ...item,
                  status: "closed",
                  gestational_age: null,
                }

              : item

          )

        );

        toast.success(
          "Pregnancy record closed"
        );

      }


      resetEditors();

      setTab(

        action.action === "close"

          ? "pregnancies"

          : "overview"

      );

      refresh();

      await refreshProfile(patientId);

    });

  }


  // ===================================================
  // CONFIRMATION DIALOG KEYBOARD HANDLING
  // ===================================================

  const modalRef =
    useRef<HTMLElement | null>(null);


  useEffect(() => {

    if (!confirmation) return;

    const previousFocus =
      document.activeElement as HTMLElement | null;

    const modal = modalRef.current;

    if (!modal) return;

    modal.focus();


    function handleKey(
      event: KeyboardEvent
    ) {

      if (
        event.key === "Escape" &&
        !lock.current
      ) {

        setConfirmation(null);

      }

      if (event.key !== "Tab") {
        return;
      }

      const focusable =
        modal?.querySelectorAll<HTMLElement>(
          'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex="0"]'
        );

      if (
        !focusable ||
        focusable.length === 0
      ) {

        event.preventDefault();

        modal?.focus();

        return;

      }

      const first = focusable[0];

      const last =
        focusable[focusable.length - 1];

      if (

        event.shiftKey &&

        (
          document.activeElement === first ||
          document.activeElement === modal
        )

      ) {

        event.preventDefault();

        last.focus();

      } else if (

        !event.shiftKey &&

        document.activeElement === last

      ) {

        event.preventDefault();

        first.focus();

      }

    }


    document.addEventListener(
      "keydown",
      handleKey
    );

    return () => {

      document.removeEventListener(
        "keydown",
        handleKey
      );

      previousFocus?.focus();

    };

  }, [confirmation]);


  // ===================================================
  // ACCESS CHECK
  // ===================================================

  if (!canAccess) {

    return (

      <section className="fm-pm-card">

        <h2>Patient access restricted</h2>

        <p className="fm-pm-description">
          Your account does not have permission
          to access patient records.
        </p>

      </section>

    );

  }


  const activePregnancy =
    pregnancies.find(
      (item) =>
        item.status === "active"
    );

  const patientActive =
    selected?.status === "active";

  const actionsDisabled =
    busy || Boolean(profileError) || !canManage;


  // ===================================================
  // WORKSPACE UI
  // ===================================================

  return (

    <div
      className="fm-pm"
      aria-busy={busy}
    >

      {/* PAGE HEADING */}

      <header className="fm-pm-heading">

        <div>

          <p className="fm-pm-breadcrumb">

            Workspace / Patients

            {selected
              ? " / Patient Profile"
              : ""}

          </p>

          <h1>

            {form

              ? editing

                ? "Edit Patient"

                : "Register Patient"

              : selected

                ? "Patient Profile"

                : "Patients"}

          </h1>

          <p className="fm-pm-description">

            Patient Records &amp; Pregnancy History

          </p>

        </div>


        {canManage && !selected && !form && (

          <button
            type="button"
            className="fm-primary-button"
            disabled={busy}
            onClick={() =>
              startPatientForm()
            }
          >
            <UserPlus size={18} />
            Register Patient
          </button>

        )}

      </header>


      {/* PATIENT REGISTRATION FORM */}

      {form ? (

        <section className="fm-pm-card">

          <div className="fm-pm-section-heading">

            <div className="fm-pm-icon">
              <UserRound size={22} />
            </div>

            <div>

              <h2>Personal Information</h2>

              <p>
                The patient ID is generated automatically.
              </p>

            </div>

          </div>


          <form onSubmit={savePatient}>

            <div className="fm-pm-form-grid">

              {fields.map((field) => (

                <label key={field.key}>

                  {field.label}

                  {field.key === "full_name" && (

                    <span className="fm-pm-required">
                      {" "}*
                    </span>

                  )}

                  <input

                    type={field.type}

                    required={
                      field.key === "full_name"
                    }

                    minLength={
                      field.key === "full_name"
                        ? 2
                        : undefined
                    }

                    maxLength={
                      "max" in field
                        ? field.max
                        : undefined
                    }

                    max={
                      field.type === "date"
                        ? todayDate()
                        : undefined
                    }

                    placeholder={
                      "placeholder" in field
                        ? field.placeholder
                        : undefined
                    }

                    value={
                      form[field.key] ?? ""
                    }

                    disabled={busy}

                    onChange={(event) =>
                      changeField(
                        field.key,
                        event.target.value
                      )
                    }

                  />

                </label>

              ))}


              <label className="fm-pm-wide">

                Additional Notes

                <textarea

                  rows={4}

                  maxLength={2000}

                  placeholder="Enter relevant information"

                  value={form.notes ?? ""}

                  disabled={busy}

                  onChange={(event) =>
                    changeField(
                      "notes",
                      event.target.value
                    )
                  }

                />

              </label>

            </div>


            {duplicateWarning && (

              <div
                className="fm-pm-warning"
                role="alert"
              >

                <AlertTriangle size={22} />

                <div>

                  <strong>
                    Possible duplicate patient
                  </strong>

                  <p>
                    A matching record may already exist.
                    Review active and archived patients
                    before creating another record.
                  </p>

                  <div className="fm-pm-actions">

                    <button
                      type="button"
                      className="fm-pm-secondary"
                      disabled={busy}
                      onClick={() => {

                        setQuery(form.full_name);

                        setOffset(0);

                        backToPatients();

                      }}
                    >
                      Search Existing Records
                    </button>

                    <button
                      type="button"
                      className="fm-pm-secondary"
                      disabled={busy}
                      onClick={() =>
                        savePatient(
                          undefined,
                          true
                        )
                      }
                    >
                      Confirm Different Patient
                    </button>

                  </div>

                </div>

              </div>

            )}


            <div className="fm-pm-actions">

              <button
                type="button"
                className="fm-pm-secondary"
                disabled={busy}
                onClick={() => {

                  setForm(null);
                  setEditing(undefined);
                  setDuplicateWarning(false);

                }}
              >
                Cancel
              </button>


              <button
                type="submit"
                className="fm-primary-button"
                disabled={
                  busy ||
                  duplicateWarning
                }
              >

                {busy ? (

                  <LoaderCircle
                    size={17}
                    className="fm-spin"
                  />

                ) : (

                  <Save size={17} />

                )}

                {busy
                  ? "Saving..."
                  : "Save Patient"}

              </button>

            </div>

          </form>

        </section>

      ) : selected ? (

        <>

          {/* PATIENT PROFILE HEADER */}

          <button
            type="button"
            className="fm-pm-secondary fm-pm-back"
            disabled={busy}
            onClick={backToPatients}
          >
            <ArrowLeft size={17} />
            All Patients
          </button>


          <section className="fm-pm-card">

            <div className="fm-pm-profile">

              <div className="fm-pm-avatar">

                {getInitials(
                  selected.full_name
                )}

              </div>


              <div className="fm-pm-profile-info">

                <h2>{selected.full_name}</h2>

                <div className="fm-pm-profile-meta">

                  <span>
                    {selected.patient_code}
                  </span>

                  <StatusLabel
                    status={selected.status}
                  />

                </div>

              </div>


              <div className="fm-pm-profile-actions">

                {patientActive ? (

                  <>

                    <button
                      className="fm-pm-secondary"
                      disabled={actionsDisabled}
                      onClick={() =>
                        startPatientForm(selected)
                      }
                    >
                      <Pencil size={16} />
                      Edit Details
                    </button>

                    <button
                      className="fm-pm-secondary"
                      disabled={actionsDisabled}
                      onClick={() =>
                        setConfirmation({
                          action: "archive",
                        })
                      }
                    >
                      <Archive size={16} />
                      Archive
                    </button>

                  </>

                ) : (

                  <button
                    className="fm-primary-button"
                    disabled={actionsDisabled}
                    onClick={() =>
                      setConfirmation({
                        action: "restore",
                      })
                    }
                  >
                    <ArchiveRestore size={17} />
                    Restore Patient
                  </button>

                )}

              </div>

            </div>

          </section>


          {/* PROFILE LOADING ERROR */}

          {profileError && (

            <div
              className="fm-pm-warning"
              role="alert"
            >

              <AlertTriangle size={21} />

              <div>

                <strong>
                  Profile could not be refreshed
                </strong>

                <p>
                  {profileError}
                </p>

                <p>
                  Displayed information may be outdated.
                  Refresh before making changes.
                </p>

                <button
                  className="fm-pm-secondary"
                  disabled={busy}
                  onClick={() =>
                    task(() =>
                      refreshProfile(
                        selected.id
                      )
                    )
                  }
                >
                  <RefreshCw size={16} />
                  Refresh Profile
                </button>

              </div>

            </div>

          )}


          {/* PROFILE TABS */}

          <nav
            className="fm-pm-tabs"
            aria-label="Patient profile sections"
          >

            {[

              {
                id: "overview",
                label: "Overview",
                icon: UserRound,
              },

              {
                id: "pregnancies",
                label: "Pregnancy Records",
                icon: Baby,
              },

              {
                id: "scans",
                label: "Scan History",
                icon: ScanLine,
              },

            ].map((item) => {

              const Icon = item.icon;

              return (

                <button

                  type="button"

                  key={item.id}

                  data-active={
                    tab === item.id
                  }

                  aria-current={
                    tab === item.id
                      ? "page"
                      : undefined
                  }

                  disabled={busy}

                  onClick={() =>
                    changeTab(
                      item.id as ProfileTab
                    )
                  }

                >

                  <Icon size={17} />

                  {item.label}

                </button>

              );

            })}

          </nav>


          {/* OVERVIEW TAB */}

          {tab === "overview" && (

            <>

              <section className="fm-pm-card">

                <div className="fm-pm-section-heading">

                  <div className="fm-pm-icon">
                    <UserRound size={21} />
                  </div>

                  <div>

                    <h2>Patient Information</h2>

                    <p>Personal and contact details</p>

                  </div>

                </div>


                <div className="fm-pm-details-grid">

                  {[

                    {
                      label: "Date of Birth",
                      value: formatMedicalDate(
                        selected.date_of_birth
                      ),
                      icon: CalendarDays,
                    },

                    {
                      label: "Phone Number",
                      value: selected.phone,
                      icon: Phone,
                    },

                    {
                      label: "Email Address",
                      value: selected.email,
                      icon: Mail,
                    },

                    {
                      label: "Address",
                      value: selected.address,
                      icon: MapPin,
                    },

                    {
                      label: "Additional Notes",
                      value: selected.notes,
                      icon: FileText,
                    },

                  ].map((item) => {

                    const Icon = item.icon;

                    return (

                      <div
                        className="fm-pm-detail"
                        key={item.label}
                      >

                        <Icon size={18} />

                        <div>

                          <small>
                            {item.label}
                          </small>

                          <strong>

                            {item.value ||
                              "Not provided"}

                          </strong>

                        </div>

                      </div>

                    );

                  })}

                </div>

              </section>


              {/* SUMMARY CARDS */}

              <div className="fm-pm-summary-grid">

                <section className="fm-pm-card">

                  <div className="fm-pm-summary">

                    <div className="fm-pm-icon">
                      <Activity size={22} />
                    </div>

                    <div>

                      <small>Pregnancy Records</small>

                      <strong>
                        {pregnancies.length}
                      </strong>

                    </div>

                  </div>

                </section>


                <section className="fm-pm-card">

                  <div className="fm-pm-summary">

                    <div className="fm-pm-icon">
                      <Baby size={22} />
                    </div>

                    <div>

                      <small>Active Pregnancy</small>

                      <strong>

                        {activePregnancy

                          ? `Pregnancy ${activePregnancy.pregnancy_number}`

                          : "None recorded"}

                      </strong>

                    </div>

                  </div>

                </section>

              </div>


              {/* CURRENT PREGNANCY SUMMARY */}

              <section className="fm-pm-card">

                <div className="fm-pm-heading">

                  <div>

                    <h2>Current Pregnancy</h2>

                    <p className="fm-pm-description">

                      Pregnancy summary

                    </p>

                  </div>

                  {activePregnancy && (

                    <button
                      className="fm-pm-secondary"
                      disabled={busy}
                      onClick={() =>
                        changeTab("pregnancies")
                      }
                    >

                      View Pregnancy

                      <ChevronRight size={16} />

                    </button>

                  )}

                </div>


                {activePregnancy ? (

                  <div className="fm-pm-details-grid">

                    <div className="fm-pm-detail">

                      <Baby size={18} />

                      <div>

                        <small>Pregnancy Type</small>

                        <strong>

                          {getPregnancyTypeLabel(
                            activePregnancy.fetus_count
                          )}

                        </strong>

                      </div>

                    </div>


                    <div className="fm-pm-detail">

                      <Activity size={18} />

                      <div>

                        <small>Gestational Age</small>

                        <strong>

                          {getGestationalAgeLabel(
                            activePregnancy
                          )}

                        </strong>

                        <small>

                          {activePregnancy.dating_requires_review
                            ? "Review Required"
                            : activePregnancy.dating_confirmed

                            ? "Confirmed dating"

                            : activePregnancy.gestational_age

                              ? "Provisional estimate"

                              : "Dating not available"}

                        </small>

                      </div>

                    </div>


                    <div className="fm-pm-detail">

                      <CalendarDays size={18} />

                      <div>

                        <small>Estimated Due Date</small>

                        <strong>

                          {formatMedicalDate(
                            activePregnancy.estimated_due_date
                          )}

                        </strong>

                      </div>

                    </div>


                    <div className="fm-pm-detail">

                      <FileText size={18} />

                      <div>

                        <small>Dating Status</small>

                        <strong>

                          {getDatingStatusLabel(activePregnancy)}

                        </strong>

                      </div>

                    </div>

                  </div>

                ) : (

                  <div className="fm-pm-empty">

                    <Baby size={35} />

                    <h3>No active pregnancy</h3>

                    <p>

                      No current record.

                    </p>

                    {patientActive && (

                      <button
                        className="fm-primary-button"
                        disabled={actionsDisabled}
                        onClick={startNewPregnancy}
                      >
                        <Plus size={17} />
                        Add Pregnancy
                      </button>

                    )}

                  </div>

                )}

              </section>

            </>

          )}


          {/* PREGNANCY MANAGEMENT TAB */}

          {tab === "pregnancies" && (

            <>

              <section className="fm-pm-card">

                <div className="fm-pm-heading">

                  <div>

                    <h2>Pregnancy Records</h2>

                    <p className="fm-pm-description">

                      {pregnancies.length} {pregnancies.length === 1 ? "pregnancy" : "pregnancies"} recorded

                    </p>

                  </div>


                  {patientActive &&
                    !pregnancyEditor &&
                    !fetusConfirmation && (

                      <button
                        className="fm-primary-button"
                        disabled={actionsDisabled}
                        onClick={startNewPregnancy}
                      >

                        <Plus size={17} />

                        New Pregnancy

                      </button>

                    )}

                </div>

              </section>


              {/* REUSABLE PREGNANCY FORM */}

              {pregnancyEditor && (

                <PregnancyForm

                  key={

                    pregnancyEditor.mode === "edit"

                      ? pregnancyEditor.pregnancy.id

                      : "new-pregnancy"

                  }

                  pregnancy={

                    pregnancyEditor.mode === "edit"

                      ? pregnancyEditor.pregnancy

                      : null

                  }

                  isClinician={isClinician}

                  busy={actionsDisabled}

                  onSave={savePregnancy}

                  onCancel={() =>
                    setPregnancyEditor(null)
                  }

                />

              )}


              {/* BABY COUNT CONFIRMATION */}

              {fetusConfirmation && (

                <FetusConfirmation

                  key={fetusConfirmation.id}

                  pregnancy={fetusConfirmation}

                  isClinician={isClinician}

                  busy={actionsDisabled}

                  onConfirm={confirmFetusCount}

                  onCancel={() =>
                    setFetusConfirmation(null)
                  }

                />

              )}


              {/* EMPTY STATE */}

              {!pregnancies.length &&
                !pregnancyEditor && (

                  <section className="fm-pm-card">

                    <div className="fm-pm-empty">

                      <Baby size={36} />

                      <h3>No pregnancy records</h3>



                    </div>

                  </section>

                )}


              {/* REUSABLE PREGNANCY OVERVIEW */}

              {pregnancies.map((pregnancy) => (

                <PregnancyOverview

                  key={pregnancy.id}

                  pregnancy={pregnancy}

                  isClinician={isClinician}

                  canManage={canManage}

                  patientActive={patientActive}

                  busy={
                    actionsDisabled ||
                    Boolean(pregnancyEditor) ||
                    Boolean(fetusConfirmation)
                  }

                  onEdit={editPregnancy}

                  onClose={(record) =>
                    setConfirmation({
                      action: "close",
                      pregnancyId: record.id,
                    })
                  }

                  onConfirmFetuses={
                    startFetusConfirmation
                  }

                />

              ))}

            </>

          )}


          {/* ULTRASOUND HISTORY TAB */}

          {tab === "scans" && (
            <PatientScanHistory
              key={selected.id}
              patientId={selected.id}
              canCreate={
                patientActive &&
                !actionsDisabled &&
                Boolean(activePregnancy?.fetuses.length)
              }
            />
          )}


        </>

      ) : (

        /* PATIENT LIST */

        <section className="fm-pm-card">

          <div className="fm-pm-toolbar">

            <div className="fm-pm-search">

              <Search size={19} />

              <input

                aria-label="Search patient records"

                placeholder="Search name, patient ID or phone"

                value={query}

                maxLength={150}

                onChange={(event) => {

                  setQuery(
                    event.target.value
                  );

                  setOffset(0);

                }}

              />

            </div>


            <select

              aria-label="Filter patient status"

              value={String(archived)}

              onChange={(event) => {

                setArchived(
                  event.target.value === "true"
                );

                setOffset(0);

              }}

            >

              <option value="false">
                Active Patients
              </option>

              <option value="true">
                Archived Patients
              </option>

            </select>


            <button
              type="button"
              className="fm-pm-secondary"
              disabled={loading || busy}
              onClick={refresh}
              aria-label="Refresh patients"
            >
              <RefreshCw size={17} />
            </button>

          </div>


          {loading ? (

            <div
              className="fm-pm-empty"
              role="status"
            >

              <LoaderCircle
                size={28}
                className="fm-spin"
              />

              <p>Loading patient records...</p>

            </div>

          ) : error ? (

            <div className="fm-pm-empty">

              <AlertTriangle size={30} />

              <h3>Unable to load patients</h3>

              <p>{error}</p>

              <button
                className="fm-pm-secondary"
                onClick={refresh}
              >
                Try Again
              </button>

            </div>

          ) : !rows.length ? (

            <div className="fm-pm-empty">

              <UsersRound size={36} />

              <h3>No matching patients</h3>

              <p>

                {query

                  ? "Try a different name or patient ID."

                  : archived

                    ? "There are no archived patients."

                    : "Register a patient to get started."}

              </p>

              {!archived && !query && (

                <button
                  className="fm-primary-button"
                  disabled={busy}
                  onClick={() =>
                    startPatientForm()
                  }
                >

                  <UserPlus size={17} />

                  Register Patient

                </button>

              )}

            </div>

          ) : (

            <div className="fm-pm-table-wrap">

              <table className="fm-pm-table">

                <thead>

                  <tr>

                    <th>Patient</th>
                    <th>Patient ID</th>
                    <th>Phone Number</th>
                    <th>Date of Birth</th>
                    <th>Status</th>
                    <th>Actions</th>

                  </tr>

                </thead>

                <tbody>

                  {rows.map((patient) => (

                    <tr key={patient.id}>

                      <td>

                        <div className="fm-pm-table-person">

                          <div className="fm-pm-small-avatar">

                            {getInitials(
                              patient.full_name
                            )}

                          </div>

                          <strong>
                            {patient.full_name}
                          </strong>

                        </div>

                      </td>

                      <td>
                        {patient.patient_code}
                      </td>

                      <td>
                        {patient.phone ||
                          "Not provided"}
                      </td>

                      <td>

                        {formatMedicalDate(
                          patient.date_of_birth
                        )}

                      </td>

                      <td>

                        <StatusLabel
                          status={patient.status}
                        />

                      </td>

                      <td>

                        <div className="fm-pm-table-actions">

                          <button

                            className="fm-pm-icon-button"

                            disabled={busy}

                            title="View patient profile"

                            aria-label={
                              `View ${patient.full_name}`
                            }

                            onClick={() =>
                              task(() =>
                                openPatient(
                                  patient.id
                                )
                              )
                            }

                          >
                            <Eye size={17} />
                          </button>


                          {patient.status === "active" && (

                            <button

                              className="fm-pm-icon-button"

                              disabled={busy}

                              title="Edit patient"

                              aria-label={
                                `Edit ${patient.full_name}`
                              }

                              onClick={() =>
                                startPatientForm(
                                  patient
                                )
                              }

                            >
                              <Pencil size={17} />
                            </button>

                          )}

                        </div>

                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>

            </div>

          )}


          {/* PAGINATION */}

          {!loading && !error && (

            <div className="fm-pm-pagination">

              <span>

                Showing{" "}

                {total ? offset + 1 : 0}

                {" - "}

                {Math.min(
                  offset + rows.length,
                  total
                )}

                {" of "}

                {total} patients

              </span>


              <div>

                <button

                  className="fm-pm-secondary"

                  disabled={
                    offset === 0 || busy
                  }

                  onClick={() =>
                    setOffset((value) =>
                      Math.max(
                        0,
                        value - PAGE_SIZE
                      )
                    )
                  }

                >

                  <ChevronLeft size={16} />

                  Previous

                </button>


                <button

                  className="fm-pm-secondary"

                  disabled={
                    offset + PAGE_SIZE >= total ||
                    busy
                  }

                  onClick={() =>
                    setOffset(
                      (value) =>
                        value + PAGE_SIZE
                    )
                  }

                >

                  Next

                  <ChevronRight size={16} />

                </button>

              </div>

            </div>

          )}

        </section>

      )}


      {/* CONFIRMATION MODAL */}

      {confirmation && selected && (

        <div className="fm-pm-modal-backdrop">

          <section

            ref={modalRef}

            tabIndex={-1}

            className="fm-pm-modal"

            role="dialog"

            aria-modal="true"

            aria-labelledby="fm-pm-confirm-title"

          >

            <button
              type="button"
              className="fm-pm-modal-close"
              aria-label="Close confirmation"
              disabled={busy}
              onClick={() =>
                setConfirmation(null)
              }
            >
              <X size={21} />
            </button>


            <div className="fm-pm-confirm-icon">
              <AlertTriangle size={28} />
            </div>


            <h2 id="fm-pm-confirm-title">

              {confirmation.action === "archive"

                ? "Archive Patient?"

                : confirmation.action === "restore"

                  ? "Restore Patient?"

                  : "Close Pregnancy Record?"}

            </h2>


            <p>

              {confirmation.action === "archive"

                ? "The patient will move to archived records. Existing records will be retained."

                : confirmation.action === "restore"

                  ? "The patient will return to the active patient list."

                  : "Confirm that this pregnancy record should be closed. Existing examination history will be retained."}

            </p>


            <strong>

              {selected.full_name}

              {" - "}

              {selected.patient_code}

            </strong>


            {confirmation.action === "close" && (

              <p>

                Pregnancy{" "}

                {pregnancies.find(
                  (item) =>
                    item.id ===
                    confirmation.pregnancyId
                )?.pregnancy_number}

              </p>

            )}


            <div className="fm-pm-actions">

              <button
                className="fm-pm-secondary"
                disabled={busy}
                onClick={() =>
                  setConfirmation(null)
                }
              >
                Cancel
              </button>

              <button
                className="fm-primary-button"
                disabled={actionsDisabled}
                onClick={confirmAction}
              >

                {busy
                  ? "Processing..."
                  : "Confirm"}

              </button>

            </div>

          </section>

        </div>

      )}

    </div>

  );

}
