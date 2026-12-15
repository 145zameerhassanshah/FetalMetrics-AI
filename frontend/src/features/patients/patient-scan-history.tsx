"use client";

import { useEffect, useState } from "react";

import Link from "next/link";

import {
  ScanLine,
  Plus,
  Eye,
  RefreshCw,
  LoaderCircle,
  ChevronLeft,
  ChevronRight,
  AlertCircle,
} from "lucide-react";

import { examinationApi } from
  "@/features/ultrasounds/examination.service";

import type { ExaminationSummary } from
  "@/features/ultrasounds/examination.types";

import {
  formatExaminationDate,
  formatGestationalAge,
} from "@/features/ultrasounds/examination.utils";


const PAGE_SIZE = 10;


interface PatientScanHistoryProps {
  patientId: string;
  canCreate?: boolean;
}


export function PatientScanHistory({
  patientId,
  canCreate = true,
}: PatientScanHistoryProps) {

  const [records, setRecords] =
    useState<ExaminationSummary[]>([]);

  const [total, setTotal] = useState(0);

  const [offset, setOffset] = useState(0);

  const [archived, setArchived] =
    useState(false);

  const [loading, setLoading] =
    useState(true);

  const [failed, setFailed] =
    useState(false);

  const [revision, setRevision] =
    useState(0);


  useEffect(() => {

    let current = true;

    setLoading(true);
    setFailed(false);

    examinationApi.list({

      patient_id: patientId,

      archived,

      offset,

      page_size: PAGE_SIZE,

    })
      .then((result) => {

        if (!current) return;

        setRecords(result.examinations);
        setTotal(result.total);

        if (offset >= result.total && offset > 0) {

          setOffset(
            result.total > 0
              ? Math.floor(
                  (result.total - 1) / PAGE_SIZE
                ) * PAGE_SIZE
              : 0
          );

        }

      })
      .catch(() => {

        if (!current) return;

        setRecords([]);
        setTotal(0);
        setFailed(true);

      })
      .finally(() => {

        if (current) {
          setLoading(false);
        }

      });

    return () => {
      current = false;
    };

  }, [
    patientId,
    archived,
    offset,
    revision,
  ]);


  function refresh() {
    setRevision((value) => value + 1);
  }


  function changeFilter(value: boolean) {
    setOffset(0);
    setArchived(value);
  }


  const patientQuery =
    encodeURIComponent(patientId);

  const newScanUrl =
    `/dashboard/ultrasounds?patientId=${patientQuery}&action=new`;

  const page =
    Math.floor(offset / PAGE_SIZE) + 1;

  const pages =
    Math.max(1, Math.ceil(total / PAGE_SIZE));


  return (

    <section className="fm-pm-card fm-exam-history">

      <div className="fm-pm-heading">

        <div className="fm-pm-section-heading">

          <div className="fm-pm-icon">
            <ScanLine size={23} />
          </div>

          <div>

            <h2>Scan History</h2>

            <p>
              {loading || failed
                ? "Patient ultrasound records"
                : `${total} saved ${total === 1 ? "scan" : "scans"}`}
            </p>

          </div>

        </div>


        <div className="fm-pm-profile-actions">

          <button
            type="button"
            className="fm-pm-secondary"
            disabled={loading}
            onClick={refresh}
            aria-label="Refresh scan history"
          >
            <RefreshCw size={17} />
            Refresh
          </button>

          {canCreate && (
            <Link
              href={newScanUrl}
              className="fm-primary-button"
            >
              <Plus size={18} />
              New Ultrasound
            </Link>
          )}

        </div>

      </div>


      <div className="fm-exam-toolbar">

        <div className="fm-exam-filters">

          <button
            type="button"
            aria-pressed={!archived}
            className={
              !archived
                ? "fm-primary-button"
                : "fm-pm-secondary"
            }
            onClick={() => changeFilter(false)}
          >
            Active Scans
          </button>

          <button
            type="button"
            aria-pressed={archived}
            className={
              archived
                ? "fm-primary-button"
                : "fm-pm-secondary"
            }
            onClick={() => changeFilter(true)}
          >
            Archived Scans
          </button>

        </div>

      </div>


      {loading ? (

        <div className="fm-pm-empty" role="status">

          <LoaderCircle
            size={30}
            className="fm-spin"
          />

          <p>Loading scans...</p>

        </div>

      ) : failed ? (

        <div className="fm-pm-empty" role="alert">

          <AlertCircle size={30} />

          <h3>Unable to load scan history</h3>

          <button
            type="button"
            className="fm-pm-secondary"
            onClick={refresh}
          >
            Try Again
          </button>

        </div>

      ) : records.length === 0 ? (

        <div className="fm-pm-empty">

          <ScanLine size={38} />

          <h3>
            {archived
              ? "No archived scans"
              : "No ultrasound scans yet"}
          </h3>

          {canCreate && !archived && (

            <Link
              href={newScanUrl}
              className="fm-primary-button"
            >
              <Plus size={18} />
              New Ultrasound
            </Link>

          )}

        </div>

      ) : (

        <>

          <div className="fm-pm-table-wrap">

            <table className="fm-pm-table">

              <thead>

                <tr>
                  <th>Scan ID</th>
                  <th>Scan Date</th>
                  <th>Pregnancy / Baby</th>
                  <th>Gestational Age</th>
                  <th>Laboratory</th>
                  <th>Images</th>
                  <th>Action</th>
                </tr>

              </thead>

              <tbody>

                {records.map((record) => (

                  <tr key={record.id}>

                    <td>
                      <strong>
                        {record.study_code}
                      </strong>
                    </td>

                    <td>
                      {formatExaminationDate(
                        record.examination_date
                      )}
                    </td>

                    <td>

                      <div className="fm-exam-patient-info">

                        <strong>
                          {record.fetus.label}
                        </strong>

                        <small>
                          Pregnancy{" "}
                          {record.pregnancy.pregnancy_number}
                        </small>

                      </div>

                    </td>

                    <td>

                      {formatGestationalAge(
                        record.gestational_age
                      )}

                      {record.gestational_age &&
                        !record.gestational_age.dating_confirmed && (

                          <small className="fm-exam-table-note">
                            Provisional
                          </small>

                        )}

                    </td>

                    <td>
                      {record.laboratory_name ||
                        "Not recorded"}
                    </td>

                    <td>
                      {record.image_count}
                    </td>

                    <td>

                      <Link
                        className="fm-pm-secondary"
                        href={
                          `/dashboard/ultrasounds?patientId=${patientQuery}` +
                          `&scanId=${encodeURIComponent(record.id)}`
                        }
                      >

                        <Eye size={16} />
                        View Scan

                      </Link>

                    </td>

                  </tr>

                ))}

              </tbody>

            </table>

          </div>


          <div className="fm-exam-pagination">

            <span className="fm-pm-description">
              {total} saved scans
            </span>

            <div className="fm-exam-pagination-actions">

              <button
                type="button"
                className="fm-pm-secondary"
                disabled={offset === 0}
                onClick={() =>
                  setOffset(
                    Math.max(0, offset - PAGE_SIZE)
                  )
                }
              >
                <ChevronLeft size={17} />
                Previous
              </button>

              <span>
                Page {page} of {pages}
              </span>

              <button
                type="button"
                className="fm-pm-secondary"
                disabled={offset + PAGE_SIZE >= total}
                onClick={() =>
                  setOffset(offset + PAGE_SIZE)
                }
              >
                Next
                <ChevronRight size={17} />
              </button>

            </div>

          </div>

        </>

      )}

    </section>

  );
}
