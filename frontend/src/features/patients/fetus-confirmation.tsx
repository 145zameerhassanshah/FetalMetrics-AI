"use client";

import {
  useState,
  useRef,
  type FormEvent,
} from "react";

import {
  Baby,
  ShieldCheck,
  AlertTriangle,
  LoaderCircle,
  CheckCircle2,
} from "lucide-react";

import { toast } from "@/services/toast";

import type {
  Pregnancy,
} from "./patient.service";


type Props = {
  pregnancy: Pregnancy;

  isClinician: boolean;

  busy?: boolean;

  onConfirm: (
    count: number
  ) => Promise<void>;

  onCancel: () => void;
};


export function FetusConfirmation({
  pregnancy,
  isClinician,
  busy = false,
  onConfirm,
  onCancel,
}: Props) {

  const [selection, setSelection] =
    useState("");

  const [otherCount, setOtherCount] =
    useState("");

  const [reviewed, setReviewed] =
    useState(false);

  const [saving, setSaving] =
    useState(false);

  const lock = useRef(false);

  const disabled =
    busy || saving;

  const existingCount =
    pregnancy.fetuses.length;

  const permitted =
    isClinician &&
    pregnancy.status === "active" &&
    existingCount === 0;

  const count =
    selection === "other"
      ? Number(otherCount)
      : Number(selection);


  function changeSelection(
    value: string
  ) {

    setSelection(value);

    setReviewed(false);

    if (value !== "other") {
      setOtherCount("");
    }

  }


  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {

    event.preventDefault();

    if (
      disabled ||
      lock.current ||
      !permitted
    ) {
      return;
    }

    if (
      !Number.isInteger(count) ||
      count < 1 ||
      count > 10 ||
      (
        selection === "other" &&
        count < 4
      )
    ) {

      toast.error(
        "Select a valid baby count"
      );

      return;
    }

    if (!reviewed) {

      toast.error(
        "Clinical confirmation required",
        "Review the documented baby count before saving."
      );

      return;
    }

    lock.current = true;
    setSaving(true);

    try {

      await onConfirm(count);

    } catch (error) {

      toast.error(
        "Unable to confirm baby count",
        error instanceof Error
          ? error.message
          : "Please try again."
      );

    } finally {

      lock.current = false;
      setSaving(false);

    }

  }


  return (

    <section className="fm-fetus-confirm">

      <div className="fm-preg-panel-heading">

        <div className="fm-pm-icon">
          <Baby size={24} />
        </div>

        <div>

          <h2>Confirm Number of Babies</h2>

          <p>
            Pregnancy {pregnancy.pregnancy_number}
          </p>

        </div>

      </div>


      {!permitted ? (

        <>

          <div className="fm-pm-warning">

            <AlertTriangle size={20} />

            <p>

              {existingCount > 0
                ? "Individual baby records already exist and cannot be automatically replaced."
                : pregnancy.status !== "active"
                  ? "This pregnancy record is closed."
                  : "Only an authorized clinician can confirm the baby count."}

            </p>

          </div>

          <div className="fm-pm-actions">

            <button
              type="button"
              className="fm-pm-secondary"
              onClick={onCancel}
            >
              Close
            </button>

          </div>

        </>

      ) : (

        <form onSubmit={handleSubmit}>

          <fieldset
            className="fm-preg-fieldset"
            disabled={disabled}
          >

            <label className="fm-fetus-label">

              Documented Pregnancy Type

              <select
                value={selection}
                required
                onChange={(event) =>
                  changeSelection(
                    event.target.value
                  )
                }
              >

                <option value="">
                  Select pregnancy type
                </option>

                <option value="1">
                  Singleton (One baby)
                </option>

                <option value="2">
                  Twins (Two babies)
                </option>

                <option value="3">
                  Triplets (Three babies)
                </option>

                <option value="other">
                  Other multiple pregnancy
                </option>

              </select>

            </label>


            {selection === "other" && (

              <label className="fm-fetus-label">

                Confirmed Number of Babies

                <input
                  type="number"
                  min={4}
                  max={10}
                  step={1}
                  required
                  value={otherCount}
                  onChange={(event) => {

                    setOtherCount(
                      event.target.value
                    );

                    setReviewed(false);

                  }}
                />

              </label>

            )}


            {Number.isInteger(count) &&
              count >= 1 &&
              count <= 10 &&
              (
                selection !== "other" ||
                count >= 4
              ) && (

                <div className="fm-fetus-preview">

                  <h3>
                    Baby Records to Create
                  </h3>

                  <div className="fm-preg-babies-grid">

                    {Array.from(
                      { length: count },
                      (_, index) => (

                        <div
                          className="fm-preg-baby-card"
                          key={index}
                        >

                          <div className="fm-preg-baby-symbol">
                            <Baby size={23} />
                          </div>

                          <div className="fm-preg-baby-details">

                            <strong>
                              Baby{" "}
                              {String.fromCharCode(
                                65 + index
                              )}
                            </strong>

                            <small>
                              New individual record
                            </small>

                          </div>

                        </div>

                      )
                    )}

                  </div>

                  <small className="fm-preg-help">

                    Record IDs will be generated
                    automatically by the server.
                    Labels do not establish clinical
                    fetal identity.

                  </small>

                </div>

              )}


            <label className="fm-preg-confirmation">

              <input
                type="checkbox"
                required
                checked={reviewed}
                onChange={(event) =>
                  setReviewed(
                    event.target.checked
                  )
                }
              />

              <div>

                <strong>
                  <ShieldCheck
                    size={16}
                    className="fm-fetus-inline-icon"
                  />

                  Clinician Confirmation

                </strong>

                <p>

                  I have reviewed the documented
                  pregnancy information and confirm
                  the number of babies.

                </p>

              </div>

            </label>

            <div className="fm-pm-warning">

              <AlertTriangle size={19} />

              <p>

                Existing baby identities must not
                be deleted or reassigned automatically.
                Later corrections require a controlled
                clinical review.

              </p>

            </div>

          </fieldset>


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
              disabled={
                disabled ||
                !reviewed ||
                !selection
              }
            >

              {saving ? (

                <LoaderCircle
                  size={17}
                  className="fm-spin"
                />

              ) : (

                <CheckCircle2 size={17} />

              )}

              {saving
                ? "Confirming..."
                : "Confirm & Create Records"}

            </button>

          </div>

        </form>

      )}

    </section>

  );
}
