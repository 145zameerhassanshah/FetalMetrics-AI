"use client";

import {
  useState,
  useRef,
  type FormEvent,
} from "react";

import {
  Baby,
  CalendarDays,
  CalendarCheck,
  ClipboardCheck,
  Save,
  LoaderCircle,
  ShieldCheck,
  AlertTriangle,
} from "lucide-react";

import { toast } from "@/services/toast";

import type {
  Pregnancy,
  PregnancyInput,
  DatingMethod,
} from "./patient.service";

import {
  DATING_METHOD_LABELS,
  PREGNANCY_TYPE_OPTIONS,
  estimateDueDate,
  formatMedicalDate,
  todayDate,
  isValidDate,
} from "./pregnancy.utils";


// =====================================================
// COMPONENT PROPS
// =====================================================

type Props = {
  pregnancy?: Pregnancy | null;
  isClinician: boolean;
  busy?: boolean;

  onSave: (
    data: PregnancyInput
  ) => Promise<void>;

  onCancel: () => void;
};


// =====================================================
// PREGNANCY FORM
// =====================================================

export function PregnancyForm({
  pregnancy,
  isClinician,
  busy = false,
  onSave,
  onCancel,
}: Props) {

  const editing = Boolean(pregnancy);

  const initialCount =
    pregnancy?.fetus_count ??
    (
      pregnancy?.fetuses.length ||
      null
    );

  const previouslyConfirmed =
    pregnancy?.dating_confirmed ?? false;

  const datesLocked =
    previouslyConfirmed &&
    !isClinician;


  // ===================================================
  // FORM STATE
  // ===================================================

  const [pregnancyType, setPregnancyType] =
    useState(

      initialCount === null

        ? "unknown"

        : initialCount > 3

          ? "other"

          : String(initialCount)

    );


  const [otherCount, setOtherCount] =
    useState(

      initialCount && initialCount > 3

        ? String(initialCount)

        : ""

    );


  const [lmp, setLmp] = useState(
    pregnancy?.lmp_date ?? ""
  );


  const [manualDue, setManualDue] =
    useState(
      pregnancy?.estimated_due_date ?? ""
    );


  const [method, setMethod] =
    useState<DatingMethod>(
      pregnancy?.dating_method ?? "unknown"
    );


  const [datingTouched, setDatingTouched] =
    useState(false);


  const [confirmed, setConfirmed] =
    useState(false);


  const [notes, setNotes] = useState(
    pregnancy?.notes ?? ""
  );


  const [saving, setSaving] =
    useState(false);


  const lock = useRef(false);

  const disabled = busy || saving;


  // ===================================================
  // AUTOMATIC DATING
  // ===================================================

  const calculatedDue =
    estimateDueDate(lmp);


  const preserveExistingDates =
    editing && !datingTouched;


  const automaticDating =
    !datesLocked &&
    !preserveExistingDates &&
    (
      method === "lmp" ||
      (
        method === "unknown" &&
        Boolean(lmp) &&
        !manualDue
      )
    );


  const effectiveDue =

    datesLocked || preserveExistingDates

      ? pregnancy?.estimated_due_date ?? null

      : automaticDating

        ? calculatedDue

        : manualDue || null;


  const effectiveMethod: DatingMethod =

    datesLocked || preserveExistingDates

      ? pregnancy?.dating_method ?? "unknown"

      : automaticDating

        ? "lmp"

        : method;


  const datingChanged =
    editing &&
    (
      (lmp || null) !== pregnancy?.lmp_date ||

      effectiveDue !==
        pregnancy?.estimated_due_date ||

      effectiveMethod !==
        pregnancy?.dating_method
    );


  const requiresReconfirmation =
    previouslyConfirmed &&
    datingChanged;


  // ===================================================
  // INPUT HANDLERS
  // ===================================================

  function changeLmp(value: string) {

    if (datesLocked) return;

    setLmp(value);

    setDatingTouched(true);

    setConfirmed(false);

    if (
      value &&
      method === "unknown" &&
      !manualDue
    ) {

      setMethod("lmp");

    }

    if (!value && method === "lmp") {

      setMethod("unknown");

      setManualDue("");

    }

  }


  function changeMethod(
    value: DatingMethod
  ) {

    if (datesLocked) return;

    setMethod(value);

    setDatingTouched(true);

    setConfirmed(false);

    if (value === "lmp") {

      setManualDue("");

    }

  }


  function changeDue(value: string) {

    if (datesLocked) return;

    setManualDue(value);

    setDatingTouched(true);

    setConfirmed(false);

  }


  function resolveCount(): number | null {

    if (editing) {

      return initialCount;

    }

    if (pregnancyType === "unknown") {

      return null;

    }

    if (pregnancyType === "other") {

      return Number(otherCount);

    }

    return Number(pregnancyType);

  }


  // ===================================================
  // SAVE PREGNANCY
  // ===================================================

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {

    event.preventDefault();

    if (
      disabled ||
      lock.current
    ) return;


    if (
      pregnancy &&
      pregnancy.status !== "active"
    ) {

      toast.error(
        "Pregnancy record is closed"
      );

      return;

    }


    const count = resolveCount();


    // Validate baby count.

    if (
      count !== null &&
      (
        !Number.isInteger(count) ||
        count < 1 ||
        count > 10
      )
    ) {

      toast.error(
        "Invalid number of babies"
      );

      return;

    }


    if (
      !editing &&
      pregnancyType === "other" &&
      (
        count === null ||
        count < 4
      )
    ) {

      toast.error(
        "Enter a number between 4 and 10"
      );

      return;

    }


    const validateDating =
      !editing ||
      datingChanged ||
      confirmed;


    if (validateDating) {

      if (
        lmp &&
        (
          !isValidDate(lmp) ||
          lmp > todayDate()
        )
      ) {

        toast.error(
          "Invalid last period date"
        );

        return;

      }


      if (
        effectiveDue &&
        !isValidDate(effectiveDue)
      ) {

        toast.error(
          "Invalid delivery date"
        );

        return;

      }


      if (
        effectiveMethod === "lmp" &&
        !lmp
      ) {

        toast.error(
          "Enter the last period date"
        );

        return;

      }


      if (
        effectiveMethod !== "unknown" &&
        !effectiveDue
      ) {

        toast.error(
          "Enter the estimated due date"
        );

        return;

      }


      if (
        lmp &&
        effectiveDue &&
        effectiveDue <= lmp
      ) {

        toast.error(
          "Invalid estimated due date"
        );

        return;

      }


      if (
        effectiveMethod === "lmp" &&
        effectiveDue !== calculatedDue
      ) {

        toast.error(
          "LMP and delivery date do not match",
          "Select LMP dating to recalculate the due date."
        );

        return;

      }

    }


    // Clinical permissions.

    if (
      confirmed &&
      (
        !isClinician ||
        !effectiveDue ||
        effectiveMethod === "unknown"
      )
    ) {

      toast.error(
        "Valid dating information is required"
      );

      return;

    }


    if (
      requiresReconfirmation &&
      !confirmed
    ) {

      toast.error(
        "Confirm the revised pregnancy dating"
      );

      return;

    }


    // Notes-only edits do not change
    // existing dating information.

    const payload: PregnancyInput = {

      fetus_count: count,

      notes: notes.trim() || null,

    };


    if (
      !editing ||
      datingChanged ||
      confirmed
    ) {

      if (!datesLocked) {

        payload.lmp_date =
          lmp || null;

        payload.estimated_due_date =
          effectiveDue;

        payload.dating_method =
          effectiveMethod;

      }

    }


    if (confirmed && isClinician) {

      payload.dating_confirmed = true;

    }


    lock.current = true;

    setSaving(true);


    try {

      await onSave(payload);

    } catch (error) {

      toast.error(

        "Unable to save pregnancy",

        error instanceof Error

          ? error.message

          : "Please try again."

      );

    } finally {

      lock.current = false;

      setSaving(false);

    }

  }


  // ===================================================
  // DATING STATUS
  // ===================================================

  const datingStatus =

    confirmed

      ? "Ready to Confirm"

      : pregnancy?.dating_requires_review &&
        !datingTouched

        ? "Review Required"

        : previouslyConfirmed &&
          !datingChanged

          ? "Confirmed"

          : effectiveDue

            ? "Pending Review"

            : "Not Recorded";


  // ===================================================
  // COMPONENT UI
  // ===================================================

  return (

    <form

      className="fm-preg-form"

      onSubmit={handleSubmit}

      aria-busy={disabled}

    >

      {/* HEADER */}

      <div className="fm-preg-form-header">

        <div className="fm-pm-icon">

          <Baby size={24} />

        </div>

        <div>

          <h2>

            {editing

              ? `Edit Pregnancy ${pregnancy?.pregnancy_number}`

              : "New Pregnancy"}

          </h2>

        </div>

      </div>


      <fieldset

        disabled={disabled}

        className="fm-preg-fieldset"

      >

        {/* PREGNANCY INFORMATION */}

        <section className="fm-preg-section">

          <div className="fm-preg-section-title">

            <Baby size={20} />

            <h3>Pregnancy Information</h3>

          </div>


          <div className="fm-pm-form-grid">

            <label>

              Pregnancy Type

              <select

                value={pregnancyType}

                disabled={editing}

                onChange={(event) =>
                  setPregnancyType(
                    event.target.value
                  )
                }

              >

                {PREGNANCY_TYPE_OPTIONS.map(
                  (option) => (

                    <option

                      key={option.value}

                      value={option.value}

                    >

                      {option.label}

                    </option>

                  )
                )}

              </select>

            </label>


            {pregnancyType === "other" && (

              <label>

                Number of Babies

                <input

                  type="number"

                  min={4}

                  max={10}

                  step={1}

                  required

                  disabled={editing}

                  value={otherCount}

                  onChange={(event) =>
                    setOtherCount(
                      event.target.value
                    )
                  }

                />

              </label>

            )}

          </div>

        </section>


        {/* PREGNANCY DATING */}

        <section className="fm-preg-section">

          <div className="fm-preg-section-title">

            <CalendarDays size={20} />

            <h3>Pregnancy Dating</h3>

          </div>


          <div className="fm-pm-form-grid">

            <label>

              Last Menstrual Period (LMP)

              <input

                type="date"

                max={todayDate()}

                value={lmp}

                disabled={datesLocked}

                onChange={(event) =>
                  changeLmp(
                    event.target.value
                  )
                }

              />

            </label>


            <label>

              Dating Method

              <select

                value={method}

                disabled={datesLocked}

                onChange={(event) =>
                  changeMethod(
                    event.target.value as DatingMethod
                  )
                }

              >

                {Object.entries(
                  DATING_METHOD_LABELS
                ).map(
                  ([value, label]) => (

                    <option

                      key={value}

                      value={value}

                    >

                      {label}

                    </option>

                  )
                )}

              </select>

            </label>


            <label>

              Estimated Due Date (EDD)

              {automaticDating || datesLocked ? (

                <div className="fm-preg-calculated-date">

                  <CalendarCheck size={21} />

                  <div>

                    <strong>

                      {formatMedicalDate(
                        effectiveDue
                      )}

                    </strong>

                    <small>

                      {datesLocked

                        ? "Confirmed Date"

                        : "Automatically Calculated"}

                    </small>

                  </div>

                </div>

              ) : (

                <input

                  type="date"

                  value={manualDue}

                  disabled={datesLocked}

                  onChange={(event) =>
                    changeDue(
                      event.target.value
                    )
                  }

                />

              )}

            </label>


            <div className="fm-preg-dating-status">

              <span>Dating Status</span>

              <strong

                data-confirmed={
                  previouslyConfirmed &&
                  !datingChanged &&
                  !pregnancy?.dating_requires_review
                }

              >

                <ShieldCheck size={18} />

                {datingStatus}

              </strong>

            </div>

          </div>


          {/* DATE RECALCULATION */}

          {!datesLocked &&
            lmp &&
            calculatedDue &&
            (
              method === "unknown" ||
              method === "lmp"
            ) &&
            !automaticDating &&
            effectiveDue !== calculatedDue && (

              <div className="fm-preg-info">

                <CalendarCheck size={19} />

                <div>

                  <p>

                    LMP-based EDD:{" "}

                    <strong>

                      {formatMedicalDate(
                        calculatedDue
                      )}

                    </strong>

                  </p>

                  <button

                    type="button"

                    className="fm-pm-secondary"

                    onClick={() => {

                      setMethod("lmp");

                      setManualDue("");

                      setDatingTouched(true);

                      setConfirmed(false);

                    }}

                  >

                    Recalculate EDD

                  </button>

                </div>

              </div>

            )}


          {/* ONLY RELEVANT DATE WARNING */}

          {pregnancy?.dating_requires_review &&
            !datingTouched && (

              <div className="fm-pm-warning">

                <AlertTriangle size={19} />

                <p>

                  Review recorded pregnancy dates.

                </p>

              </div>

            )}


          {/* CONFIRMATION PROTECTION */}

          {requiresReconfirmation && (

            <div className="fm-pm-warning">

              <AlertTriangle size={19} />

              <p>

                Revised dating requires confirmation.

              </p>

            </div>

          )}


          {/* CLINICIAN CONFIRMATION */}

          {isClinician &&
            effectiveDue &&
            effectiveMethod !== "unknown" &&
            (
              !previouslyConfirmed ||
              datingChanged ||
              pregnancy?.dating_requires_review
            ) && (

              <label className="fm-preg-confirmation">

                <input

                  type="checkbox"

                  checked={confirmed}

                  onChange={(event) =>
                    setConfirmed(
                      event.target.checked
                    )
                  }

                />

                <strong>

                  Confirm Pregnancy Dating

                </strong>

              </label>

            )}

        </section>


        {/* NOTES */}

        <section className="fm-preg-section">

          <div className="fm-preg-section-title">

            <ClipboardCheck size={20} />

            <h3>Notes</h3>

          </div>

          <label className="fm-preg-notes">

            <textarea

              aria-label="Pregnancy notes"

              rows={4}

              maxLength={2000}

              placeholder="Additional notes..."

              value={notes}

              onChange={(event) =>
                setNotes(
                  event.target.value
                )
              }

            />

          </label>

        </section>

      </fieldset>


      {/* FORM ACTIONS */}

      <div className="fm-pm-actions">

        <button

          type="button"

          className="fm-pm-secondary"

          disabled={disabled}

          onClick={onCancel}

        >

          Cancel

        </button>


        <button

          type="submit"

          className="fm-primary-button"

          disabled={disabled}

        >

          {saving ? (

            <LoaderCircle

              size={17}

              className="fm-spin"

            />

          ) : (

            <Save size={17} />

          )}


          {saving

            ? "Saving..."

            : editing

              ? "Save Changes"

              : "Save Pregnancy"}

        </button>

      </div>

    </form>

  );

}
