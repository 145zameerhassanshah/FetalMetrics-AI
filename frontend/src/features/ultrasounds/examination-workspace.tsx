"use client";

import {
  useEffect,
  useRef,
  useState,
} from "react";

import {
  Plus,
  Search,
  ScanLine,
  RefreshCw,
  LoaderCircle,
  Eye,
  Archive,
  ChevronLeft,
  ChevronRight,
  ClipboardList,
  AlertCircle,
} from "lucide-react";

import { useSession } from "@/features/auth/session-gate";
import { toast } from "@/services/toast";

import { examinationApi } from "./examination.service";

import { ExaminationForm } from "./examination-form";

import {
  ExaminationDetail,
} from "./examination-detail";

import {
  MeasurementComparison,
} from "./measurement-comparison";

import type {
  ExaminationDetail as ScanDetail,
  ExaminationSummary,
} from "./examination.types";

import {
  formatExaminationDate,
  formatGestationalAge,
} from "./examination.utils";


const PAGE_SIZE = 20;


// Workspace views

type WorkspaceView =
  | "list"
  | "create"
  | "detail"
  | "comparison";


interface ComparisonContext {
  patientId: string;
  pregnancyId: string;
  fetusId: string;
}


interface ExaminationWorkspaceProps {
  patientId?: string;
  initialScanId?: string;
  initialImageId?: string;
  startNew?: boolean;
}


// Main ultrasound workspace

export function ExaminationWorkspace({
  patientId,
  initialScanId,
  initialImageId,
  startNew = false,
}: ExaminationWorkspaceProps) {
  const canWrite=!!useSession()?.permissions.includes("scans.write");

  const [view, setView] =
    useState<WorkspaceView>(
      startNew && canWrite ? "create" : "list"
    );

  const [records, setRecords] =
    useState<ExaminationSummary[]>([]);

  const [selected, setSelected] =
    useState<ScanDetail | null>(null);

  const [comparison, setComparison] =
    useState<ComparisonContext | null>(null);

  const [query, setQuery] =
    useState("");

  const [archived, setArchived] =
    useState(false);

  const [offset, setOffset] =
    useState(0);

  const [total, setTotal] =
    useState(0);

  const [loading, setLoading] =
    useState(true);

  const [opening, setOpening] =
    useState(false);

  const [listFailed, setListFailed] =
    useState(false);

  const [revision, setRevision] =
    useState(0);

  const requestVersion = useRef(0);

  const openLock = useRef(false);


  useEffect(() => {
    if (!initialScanId) return;
    let current = true;
    setOpening(true);
    examinationApi.detail(initialScanId).then(result => {
      if (!current) return;
      if (patientId && result.patient.id !== patientId) throw new Error("Scan unavailable");
      setSelected(result); setComparison(null); setView("detail");
    }).catch(() => { if (current) toast.error("Unable to open scan"); }).finally(() => { if (current) setOpening(false); });
    return () => { current = false; };
  }, [initialScanId, patientId]);

  // Load actual database records

  useEffect(() => {

    if (view !== "list") return;

    let current = true;

    setLoading(true);
    setListFailed(false);

    const timer = setTimeout(() => {

      examinationApi.list({
        q: query,
        patient_id: patientId,
        archived,
        offset,
        page_size: PAGE_SIZE,
      })
        .then((result) => {

          if (!current) return;

          setRecords(result.examinations);
          setTotal(result.total);

          // Correct page after archiving
          // the final record on a page.

          if (
            result.total > 0 &&
            offset >= result.total
          ) {
            setOffset(
              Math.floor(
                (result.total - 1) / PAGE_SIZE
              ) * PAGE_SIZE
            );
          } else if (
            result.total === 0 &&
            offset !== 0
          ) {
            setOffset(0);
          }

        })
        .catch(() => {

          if (!current) return;

          setListFailed(true);
          setRecords([]);
          setTotal(0);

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
    patientId,
    view,
  ]);


  // Invalidate old detail requests

  useEffect(() => {
    return () => {
      requestVersion.current += 1;
    };
  }, []);


  // Refresh saved records

  function refresh() {
    setRevision(
      (current) => current + 1
    );
  }


  // Search and pagination

  function updateSearch(value: string) {
    setQuery(value);
    setOffset(0);
  }


  function changeFilter(value: boolean) {
    setArchived(value);
    setOffset(0);
  }


  // Return to scan list

  function showList() {

    if (!canWrite || openLock.current || opening) return;

    requestVersion.current += 1;

    setSelected(null);
    setComparison(null);
    setView("list");

    refresh();
  }


  // Start new scan

  function newScan() {

    if (openLock.current || opening) return;

    requestVersion.current += 1;

    setSelected(null);
    setComparison(null);
    setView("create");
  }


  // Open saved scan

  async function openScan(
    examinationId: string
  ) {

    if (openLock.current || opening) return;

    openLock.current = true;

    const version =
      ++requestVersion.current;

    setOpening(true);

    try {

      const result =
        await examinationApi.detail(
          examinationId
        );

      if (
        version !== requestVersion.current
      ) return;

      setSelected(result);
      setComparison(null);
      setView("detail");

    } catch {

      if (
        version === requestVersion.current
      ) {

        toast.error(
          "Unable to open scan",
          "Please refresh and try again."
        );

      }

    } finally {

      openLock.current = false;

      if (
        version === requestVersion.current
      ) {
        setOpening(false);
      }

    }
  }


  // Handle new scan registration

  function handleSaved(
    examination: ScanDetail
  ) {

    setSelected(examination);
    setComparison(null);
    setView("detail");

    refresh();
  }


  // Synchronize updated scan details

  function handleUpdated(
    examination: ScanDetail
  ) {

    setSelected(examination);

    refresh();
  }


  // Open baby's measurement comparison

  function openComparison(
    selectedPatientId: string,
    pregnancyId: string,
    fetusId: string
  ) {

    setComparison({
      patientId: selectedPatientId,
      pregnancyId,
      fetusId,
    });

    setView("comparison");
  }


  function closeComparison() {

    if (opening) return;

    setComparison(null);

    if (selected) {
      setView("detail");
    } else {
      setView("list");
    }
  }


  const currentPage =
    Math.floor(offset / PAGE_SIZE) + 1;

  const totalPages = Math.max(
    1,
    Math.ceil(total / PAGE_SIZE)
  );

  const hasPrevious =
    offset > 0;

  const hasNext =
    offset + PAGE_SIZE < total;


  // New ultrasound form

  if (view === "create" && canWrite) {

    return (
      <div className="fm-pm fm-exam-workspace">

        <header className="fm-pm-heading">

          <div>
            <h1>Ultrasound Scans</h1>

            <p className="fm-pm-description">
              New Ultrasound
            </p>
          </div>

        </header>

        <ExaminationForm
          patientId={patientId}
          onSaved={handleSaved}
          onCancel={showList}
        />

      </div>
    );
  }


  // Saved scan details

  if (
    view === "detail" &&
    selected
  ) {

    return (
      <div className="fm-pm fm-exam-workspace">

        <ExaminationDetail
          key={selected.id}
          examination={selected}
          initialImageId={selected.id === initialScanId ? initialImageId : undefined}
          onBack={showList}
          onUpdated={handleUpdated}
          onCompare={openComparison}
        />

      </div>
    );
  }


  // Measurement comparison

  if (
    view === "comparison" &&
    comparison
  ) {

    return (
      <div className="fm-pm fm-exam-workspace">

        {opening && (
          <div
            className="fm-exam-processing"
            role="status"
          >
            <LoaderCircle
              size={20}
              className="fm-spin"
            />

            Opening scan...
          </div>
        )}

        <MeasurementComparison
          key={comparison.fetusId}
          patientId={comparison.patientId}
          pregnancyId={comparison.pregnancyId}
          fetusId={comparison.fetusId}
          onBack={closeComparison}
          onOpenScan={(id) => {
            void openScan(id);
          }}
        />

      </div>
    );
  }


  // Main scan list

  return (
    <div className="fm-pm fm-exam-workspace">

      {/* Page heading */}

      <header className="fm-pm-heading">

        <div>

          <h1>Ultrasound Scans</h1>

          <p className="fm-pm-description">
            Patient Scans & Measurement History
          </p>

        </div>

        <button
          type="button"
          className="fm-primary-button"
          disabled={opening || !canWrite}
          onClick={newScan}
        >

          <Plus size={19} />

          New Ultrasound

        </button>

      </header>


      {/* Scan list */}

      <section className="fm-pm-card">

        <div className="fm-pm-heading">

          <div className="fm-pm-section-heading">

            <div className="fm-pm-icon">
              <ClipboardList size={23} />
            </div>

            <div>

              <h2>Scan Records</h2>

              <p>
                {loading || listFailed
                  ? "Saved ultrasound records"
                  : `${total} ${
                      archived
                        ? "archived"
                        : "active"
                    } ${
                      total === 1
                        ? "scan"
                        : "scans"
                    }`}
              </p>

            </div>

          </div>


          <button
            type="button"
            className="fm-pm-secondary"
            disabled={loading || opening}
            onClick={refresh}
          >

            <RefreshCw size={17} />

            Refresh

          </button>

        </div>


        {/* Search and filters */}

        <div className="fm-exam-toolbar">

          <div className="fm-pm-search">

            <Search size={19} />

            <input
              type="search"
              placeholder="Search patient, Scan ID or laboratory"
              aria-label="Search ultrasound scans"
              value={query}
              maxLength={150}
              disabled={opening}
              onChange={(event) =>
                updateSearch(
                  event.target.value
                )
              }
            />

          </div>


          <div className="fm-exam-filters">

            <button
              type="button"
              className={
                !archived
                  ? "fm-primary-button"
                  : "fm-pm-secondary"
              }
              aria-pressed={!archived}
              disabled={opening}
              onClick={() =>
                changeFilter(false)
              }
            >

              <ScanLine size={17} />

              Active

            </button>


            <button
              type="button"
              className={
                archived
                  ? "fm-primary-button"
                  : "fm-pm-secondary"
              }
              aria-pressed={archived}
              disabled={opening}
              onClick={() =>
                changeFilter(true)
              }
            >

              <Archive size={17} />

              Archived

            </button>

          </div>

        </div>


        {/* Loading state */}

        {loading && (

          <div
            className="fm-pm-empty"
            role="status"
          >

            <LoaderCircle
              size={32}
              className="fm-spin"
            />

            <p>Loading scans...</p>

          </div>

        )}


        {/* Friendly error state */}

        {!loading && listFailed && (

          <div
            className="fm-pm-empty"
            role="alert"
          >

            <AlertCircle size={34} />

            <h3>Unable to Load Scans</h3>

            <p>
              Please check the connection
              and try again.
            </p>

            <button
              type="button"
              className="fm-pm-secondary"
              onClick={refresh}
            >

              <RefreshCw size={16} />

              Try Again

            </button>

          </div>

        )}


        {/* Empty state */}

        {!loading &&
          !listFailed &&
          records.length === 0 && (

            <div className="fm-pm-empty">

              <ScanLine size={42} />

              <h3>

                {query.trim()
                  ? "No Matching Scans"
                  : archived
                    ? "No Archived Scans"
                    : "No Ultrasound Scans"}

              </h3>

              {query.trim() ? (

                <button
                  type="button"
                  className="fm-pm-secondary"
                  onClick={() =>
                    updateSearch("")
                  }
                >
                  Clear Search
                </button>

              ) : !archived ? (

                <button
                  type="button"
                  className="fm-primary-button"
                  disabled={!canWrite}
                  onClick={newScan}
                >

                  <Plus size={18} />

                  New Ultrasound

                </button>

              ) : null}

            </div>

        )}


        {/* Scan records table */}

        {!loading &&
          !listFailed &&
          records.length > 0 && (

            <div className="fm-pm-table-wrap">

              <table className="fm-pm-table">

                <thead>

                  <tr>

                    <th>Patient</th>
                    <th>Scan ID</th>
                    <th>Baby</th>
                    <th>Scan Date</th>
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

                        <div className="fm-exam-patient-info">

                          <strong>
                            {record.patient.full_name}
                          </strong>

                          <small>
                            {record.patient.patient_code}
                          </small>

                        </div>

                      </td>


                      <td>

                        <strong>
                          {record.study_code}
                        </strong>

                      </td>


                      <td>

                        <div className="fm-exam-patient-info">

                          <strong>
                            {record.fetus.label}
                          </strong>

                          <small>

                            Pregnancy{" "}
                            {
                              record.pregnancy
                                .pregnancy_number
                            }

                          </small>

                        </div>

                      </td>


                      <td>

                        {formatExaminationDate(
                          record.examination_date
                        )}

                      </td>


                      <td>

                        {formatGestationalAge(
                          record.gestational_age
                        )}

                        {record.gestational_age &&
                          !record.gestational_age
                            .dating_confirmed && (

                              <small className="fm-exam-table-note">
                                {" "}Provisional
                              </small>

                          )}

                      </td>


                      <td>

                        {record.laboratory_name ||
                          "Not Recorded"}

                      </td>


                      <td>

                        {record.image_count}

                      </td>


                      <td>

                        <button
                          type="button"
                          className="fm-pm-secondary"
                          disabled={opening}
                          onClick={() =>
                            void openScan(record.id)
                          }
                        >

                          <Eye size={16} />

                          View Scan

                        </button>

                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>

            </div>

        )}


        {/* Detail opening status */}

        {opening && (

          <div
            className="fm-exam-processing"
            role="status"
          >

            <LoaderCircle
              size={20}
              className="fm-spin"
            />

            Opening scan...

          </div>

        )}


        {/* Pagination */}

        {!loading &&
          !listFailed &&
          total > 0 && (

            <div className="fm-exam-pagination">

              <span className="fm-pm-description">

                Showing{" "}

                {offset + 1}

                {"–"}

                {Math.min(
                  offset + records.length,
                  total
                )}

                {" of "}

                {total} scans

              </span>


              <div className="fm-exam-pagination-actions">

                <button
                  type="button"
                  className="fm-pm-secondary"
                  disabled={
                    !hasPrevious ||
                    loading ||
                    opening
                  }
                  onClick={() =>
                    setOffset(
                      Math.max(
                        0,
                        offset - PAGE_SIZE
                      )
                    )
                  }
                >

                  <ChevronLeft size={18} />

                  Previous

                </button>


                <span>

                  Page {currentPage} of {totalPages}

                </span>


                <button
                  type="button"
                  className="fm-pm-secondary"
                  disabled={
                    !hasNext ||
                    loading ||
                    opening
                  }
                  onClick={() =>
                    setOffset(
                      offset + PAGE_SIZE
                    )
                  }
                >

                  Next

                  <ChevronRight size={18} />

                </button>

              </div>

            </div>

        )}

      </section>

    </div>
  );
}


export default ExaminationWorkspace;
