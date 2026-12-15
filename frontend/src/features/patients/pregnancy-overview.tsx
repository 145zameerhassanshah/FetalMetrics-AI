"use client";

import {
  Baby,
  CalendarDays,
  CalendarCheck,
  Activity,
  ShieldCheck,
  ClipboardCheck,
  FileText,
  Pencil,
  CheckCircle2,
  AlertCircle,
  Archive,
} from "lucide-react";

import type {
  Pregnancy,
} from "./patient.service";

import {
  DATING_METHOD_LABELS,
  formatMedicalDate,
  getGestationalAgeLabel,
  getDatingStatusLabel,
  getPregnancyTypeLabel,
  getBabyCountLabel,
} from "./pregnancy.utils";


// =====================================================
// COMPONENT PROPS
// =====================================================

type Props = {

  pregnancy: Pregnancy;

  isClinician: boolean;

  patientActive: boolean;

  canManage?: boolean;

  busy?: boolean;

  onEdit: (
    pregnancy: Pregnancy
  ) => void;

  onClose: (
    pregnancy: Pregnancy
  ) => void;

  onConfirmFetuses: (
    pregnancy: Pregnancy
  ) => void;

};


// =====================================================
// PREGNANCY OVERVIEW
// =====================================================

export function PregnancyOverview({

  pregnancy,

  isClinician,

  patientActive,

  canManage = true,

  busy = false,

  onEdit,

  onClose,

  onConfirmFetuses,

}: Props) {


  // ===================================================
  // RECORD STATUS AND PERMISSIONS
  // ===================================================

  const active =
    pregnancy.status === "active";

  const canEdit =
    canManage &&
    patientActive &&
    active;

  const canClose =
    isClinician &&
    patientActive &&
    active;

  const canConfirm =
    isClinician &&
    patientActive &&
    active;

  const count =
    pregnancy.fetus_count ??
    (
      pregnancy.fetuses.length ||
      null
    );

  const requiresReview =
    pregnancy.dating_requires_review ||
    pregnancy.dating_status === "Requires Review";

  const confirmed =
    pregnancy.dating_confirmed &&
    !requiresReview;


  // ===================================================
  // PREGNANCY METRICS
  // ===================================================

  const metrics = [

    {
      label: "Pregnancy Type",

      value: getPregnancyTypeLabel(
        count
      ),

      icon: Baby,

      theme: "teal",

      note: getBabyCountLabel(
        count
      ),
    },

    {
      label: "Gestational Age",

      value: getGestationalAgeLabel(
        pregnancy
      ),

      icon: Activity,

      theme: "blue",

      note:
        !active

          ? "Closed Record"

          : requiresReview

            ? "Review Required"

            : pregnancy.gestational_age

              ? confirmed

                ? "Confirmed Dating"

                : "Estimated"

              : "Not Recorded",
    },

    {
      label: "Estimated Due Date",

      value: formatMedicalDate(
        pregnancy.estimated_due_date
      ),

      icon: CalendarCheck,

      theme: "purple",

      note:
        getDatingStatusLabel(
          pregnancy
        ),
    },

    {
      label: "Last Period Date",

      value: formatMedicalDate(
        pregnancy.lmp_date
      ),

      icon: CalendarDays,

      theme: "orange",

      note: "LMP",
    },

  ];


  // ===================================================
  // FORMAT CONFIRMATION DATE
  // ===================================================

  const confirmationDate =

    pregnancy.dating_confirmed_at

      ? new Date(
          pregnancy.dating_confirmed_at *
          1000
        ).toLocaleDateString(
          "en-GB",
          {
            day: "2-digit",
            month: "short",
            year: "numeric",
          }
        )

      : "—";


  // ===================================================
  // COMPONENT UI
  // ===================================================

  return (

    <article

      className="fm-preg-overview"

      aria-busy={busy}

    >

      {/* PREGNANCY HEADER */}

      <header className="fm-preg-overview-header">

        <div className="fm-preg-overview-identity">

          <div className="fm-preg-overview-icon">

            <Baby size={26} />

          </div>


          <div>

            <div className="fm-preg-overview-title">

              <h2>

                Pregnancy{" "}

                {String(
                  pregnancy.pregnancy_number
                ).padStart(2, "0")}

              </h2>


              <span

                className="fm-pm-status"

                data-status={
                  pregnancy.status
                }

              >

                {pregnancy.status}

              </span>

            </div>


            <p>

              {active

                ? "Current Pregnancy"

                : "Previous Pregnancy"}

            </p>

          </div>

        </div>


        {/* ACTION BUTTONS */}

        <div className="fm-pm-profile-actions">

          {canEdit && (

            <button

              type="button"

              className="fm-pm-secondary"

              disabled={busy}

              onClick={() =>
                onEdit(pregnancy)
              }

            >

              <Pencil size={16} />

              Edit Pregnancy

            </button>

          )}


          {canClose && (

            <button

              type="button"

              className="fm-pm-secondary"

              disabled={busy}

              onClick={() =>
                onClose(pregnancy)
              }

            >

              <Archive size={16} />

              Close Pregnancy

            </button>

          )}

        </div>

      </header>


      {/* PREGNANCY METRIC CARDS */}

      <div className="fm-preg-metrics">

        {metrics.map((item) => {

          const Icon = item.icon;

          return (

            <section

              className="fm-preg-metric"

              key={item.label}

            >

              <div

                className="fm-preg-metric-icon"

                data-theme={item.theme}

              >

                <Icon size={20} />

              </div>


              <span className="fm-preg-metric-label">

                {item.label}

              </span>


              <strong className="fm-preg-metric-value">

                {item.value}

              </strong>


              <small>

                {item.note}

              </small>

            </section>

          );

        })}

      </div>


      {/* PREGNANCY DATING */}

      <section className="fm-preg-dating-panel">

        <div className="fm-preg-panel-heading">

          <div className="fm-pm-icon">

            <ShieldCheck size={21} />

          </div>

          <h3>Pregnancy Dating</h3>

        </div>


        <div className="fm-preg-dating-grid">

          <div>

            <small>Dating Method</small>

            <strong>

              {
                DATING_METHOD_LABELS[
                  pregnancy.dating_method
                ] || "Not Recorded"
              }

            </strong>

          </div>


          <div>

            <small>Dating Status</small>

            <strong

              className="fm-preg-confirmed-label"

              data-confirmed={confirmed}

            >

              {confirmed ? (

                <CheckCircle2 size={16} />

              ) : (

                <AlertCircle size={16} />

              )}


              {getDatingStatusLabel(
                pregnancy
              )}

            </strong>

          </div>


          <div>

            <small>Confirmation Date</small>

            <strong>

              {confirmed

                ? confirmationDate

                : "—"}

            </strong>

          </div>

        </div>


        {/* ONLY DISPLAY WHEN REVIEW IS REQUIRED */}

        {requiresReview && (

          <div

            className="fm-preg-overview-notice"

            role="alert"

          >

            <AlertCircle size={19} />

            <p>

              Review pregnancy dates.

            </p>


            {canEdit && (

              <button

                type="button"

                className="fm-pm-secondary"

                disabled={busy}

                onClick={() =>
                  onEdit(pregnancy)
                }

              >

                <Pencil size={15} />

                Review Dates

              </button>

            )}

          </div>

        )}


        {/* OPTIONAL DATING CONFIRMATION ACTION */}

        {!confirmed &&
          !requiresReview &&
          canConfirm &&
          pregnancy.estimated_due_date &&
          pregnancy.dating_method !== "unknown" && (

            <div className="fm-pm-actions">

              <button

                type="button"

                className="fm-pm-secondary"

                disabled={busy}

                onClick={() =>
                  onEdit(pregnancy)
                }

              >

                <ShieldCheck size={16} />

                Confirm Dating

              </button>

            </div>

          )}

      </section>


      {/* BABY RECORDS */}

      <section className="fm-preg-babies-panel">

        <div className="fm-preg-panel-heading">

          <div className="fm-pm-icon">

            <Baby size={21} />

          </div>


          <div>

            <h3>Baby Records</h3>

            <p>

              {getBabyCountLabel(count)}

            </p>

          </div>

        </div>


        {pregnancy.fetuses.length === 0 ? (

          <div className="fm-preg-babies-empty">

            <Baby size={30} />

            <h3>

              Baby Count Not Confirmed

            </h3>


            {canConfirm && (

              <button

                type="button"

                className="fm-primary-button"

                disabled={busy}

                onClick={() =>
                  onConfirmFetuses(
                    pregnancy
                  )
                }

              >

                <ClipboardCheck size={17} />

                Confirm Number of Babies

              </button>

            )}

          </div>

        ) : (

          <div className="fm-preg-babies-grid">

            {pregnancy.fetuses.map((fetus) => (

              <div

                className="fm-preg-baby-card"

                key={fetus.id}

              >

                <div className="fm-preg-baby-symbol">

                  <Baby size={25} />

                </div>


                <div className="fm-preg-baby-details">

                  <strong>

                    {fetus.label}

                  </strong>


                  <small>

                    Baby No.{" "}

                    {String(
                      fetus.fetus_number
                    ).padStart(2, "0")}

                  </small>


                  <span>

                    <CheckCircle2 size={13} />

                    Registered

                  </span>

                </div>

              </div>

            ))}

          </div>

        )}

      </section>


      {/* NOTES */}

      {pregnancy.notes?.trim() && (

        <section className="fm-preg-notes-panel">

          <div className="fm-preg-panel-heading">

            <div className="fm-pm-icon">

              <FileText size={21} />

            </div>

            <h3>Notes</h3>

          </div>


          <p className="fm-preg-notes-content">

            {pregnancy.notes}

          </p>

        </section>

      )}

    </article>

  );

}
