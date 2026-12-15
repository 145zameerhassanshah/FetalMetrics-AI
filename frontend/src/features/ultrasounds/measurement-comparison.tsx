"use client";

import {
  useEffect,
  useMemo,
  useState,
} from "react";

import {
  ArrowLeft,
  Activity,
  CalendarDays,
  Building2,
  Ruler,
  Baby,
  History,
  RefreshCw,
  LoaderCircle,
  AlertTriangle,
  ChartNoAxesCombined,
  Eye,
} from "lucide-react";

import { examinationApi } from "./examination.service";

import type {
  MeasurementComparisonResponse,
  MeasurementHistoryPoint,
} from "./examination.types";

import {
  formatExaminationDate,
  formatGestationalAge,
  formatHC,
  errorText,
} from "./examination.utils";


interface MeasurementComparisonProps {
  patientId: string;
  pregnancyId: string;
  fetusId: string;
  onBack: () => void;
  onOpenScan?: (
    examinationId: string,
    imageId?: string
  ) => void;
}


// Date utilities

function dateTimestamp(value: string): number {
  return Date.parse(
    `${value.slice(0, 10)}T00:00:00Z`
  );
}


// Measurement difference formatting

function formatDifference(
  value: number | null
): string {
  if (
    value === null ||
    !Number.isFinite(value)
  ) {
    return "Not Available";
  }

  const sign = value > 0 ? "+" : "";

  return `${sign}${value.toFixed(1)} mm`;
}


// Validate saved measurements

function validMeasurement(
  measurement: MeasurementHistoryPoint
): boolean {
  return (
    Number.isFinite(measurement.hc_mm) &&
    measurement.hc_mm > 0 &&
    Number.isFinite(
      dateTimestamp(
        measurement.examination_date
      )
    )
  );
}


// Reusable chart component

function MeasurementChart({
  measurements,
}: {
  measurements: MeasurementHistoryPoint[];
}) {

  const [activeImageId, setActiveImageId] =
    useState<string | null>(null);

  const points = useMemo(() => {
    return measurements
      .filter(validMeasurement)
      .sort(
        (a, b) =>
          dateTimestamp(a.examination_date) -
          dateTimestamp(b.examination_date)
      );
  }, [measurements]);

  if (!points.length) {
    return (
      <div className="fm-pm-empty">
        <ChartNoAxesCombined size={38} />
        <h3>No Measurements Available</h3>
        <p>
          Saved measurements will appear here.
        </p>
      </div>
    );
  }

  const width = 900;
  const height = 320;

  const padding = {
    top: 30,
    right: 35,
    bottom: 65,
    left: 70,
  };

  const plotWidth =
    width - padding.left - padding.right;

  const plotHeight =
    height - padding.top - padding.bottom;

  const timestamps = points.map(
    (point) =>
      dateTimestamp(point.examination_date)
  );

  const minDate = Math.min(...timestamps);
  const maxDate = Math.max(...timestamps);

  const values = points.map(
    (point) => point.hc_mm
  );

  const minValue = Math.min(...values);
  const maxValue = Math.max(...values);

  const range = Math.max(
    maxValue - minValue,
    20
  );

  const yMin = Math.max(
    0,
    Math.floor(
      (minValue - range * 0.15) / 10
    ) * 10
  );

  const yMax = Math.max(
    yMin + 10,
    Math.ceil(
      (maxValue + range * 0.15) / 10
    ) * 10
  );

  function xPosition(timestamp: number) {
    if (maxDate === minDate) {
      return padding.left + plotWidth / 2;
    }

    return (
      padding.left +
      (
        (timestamp - minDate) /
        (maxDate - minDate)
      ) * plotWidth
    );
  }

  function yPosition(value: number) {
    return (
      padding.top +
      (
        1 - (value - yMin) / (yMax - yMin)
      ) * plotHeight
    );
  }

  const coordinates = points.map(
    (point) => ({
      ...point,
      x: xPosition(
        dateTimestamp(
          point.examination_date
        )
      ),
      y: yPosition(point.hc_mm),
    })
  );

  const distinctDates = [
    ...new Set(
      points.map(
        (point) => point.examination_date
      )
    ),
  ];

  const tickCount = Math.min(
    distinctDates.length,
    6
  );

  const displayedDates =
    tickCount === 1
      ? [distinctDates[0]]
      : Array.from(
          { length: tickCount },
          (_, index) => distinctDates[
            Math.round(
              index *
              (distinctDates.length - 1) /
              (tickCount - 1)
            )
          ]
        );

  const yTicks = Array.from(
    { length: 5 },
    (_, index) =>
      yMin + ((yMax - yMin) / 4) * index
  );

  const activePoint =
    coordinates.find(
      (point) =>
        point.image_id === activeImageId
    ) ?? null;

  // Connect only comparable measurements:
  // one measurement per date, same model,
  // same calibration method, different scans.

  const sameModel =
    Boolean(points[0].model_code) &&
    points.every(
      (point) =>
        point.model_code ===
        points[0].model_code
    );

  const sameScaleMethod =
    Boolean(points[0].calibration_source) &&
    points.every(
      (point) =>
        point.calibration_source ===
        points[0].calibration_source
    );

  const distinctScans = new Set(
    points.map(
      (point) => point.examination_id
    )
  );

  const canConnect =
    points.length >= 2 &&
    distinctDates.length === points.length &&
    distinctScans.size === points.length &&
    sameModel &&
    sameScaleMethod;

  const linePath = coordinates
    .map(
      (point, index) =>
        `${index === 0 ? "M" : "L"} ` +
        `${point.x} ${point.y}`
    )
    .join(" ");

  return (
    <div className="fm-exam-chart">

      <div className="fm-exam-chart-legend">

        <span className="fm-exam-chart-dot" />

        <span>
          AI Head Circumference
        </span>

      </div>

      <div className="fm-exam-chart-scroll">

        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="fm-exam-chart-svg"
          role="img"
          aria-label="Recorded head circumference measurements by scan date"
        >

          {/* Horizontal grid */}

          {yTicks.map((tick) => (
            <g key={tick}>

              <line
                x1={padding.left}
                x2={width - padding.right}
                y1={yPosition(tick)}
                y2={yPosition(tick)}
                stroke="#dce5ed"
                strokeDasharray="5 5"
              />

              <text
                x={padding.left - 12}
                y={yPosition(tick) + 4}
                textAnchor="end"
                fontSize="12"
                fill="#64748b"
              >
                {Number(
                  tick.toFixed(1)
                )}
              </text>

            </g>
          ))}


          {/* Chart axes */}

          <line
            x1={padding.left}
            x2={padding.left}
            y1={padding.top}
            y2={height - padding.bottom}
            stroke="#94a3b8"
          />

          <line
            x1={padding.left}
            x2={width - padding.right}
            y1={height - padding.bottom}
            y2={height - padding.bottom}
            stroke="#94a3b8"
          />


          {/* Measurement unit */}

          <text
            x={padding.left}
            y={15}
            fontSize="12"
            fontWeight="600"
            fill="#64748b"
          >
            HC (mm)
          </text>


          {/* Date axis */}

          {displayedDates.map((date) => (
            <text
              key={date}
              x={xPosition(
                dateTimestamp(date)
              )}
              y={height - padding.bottom + 26}
              textAnchor="middle"
              fontSize="11"
              fill="#64748b"
            >
              {formatExaminationDate(date)}
            </text>
          ))}

          <text
            x={padding.left + plotWidth / 2}
            y={height - 8}
            textAnchor="middle"
            fontSize="12"
            fill="#64748b"
          >
            Scan Date
          </text>


          {/* Connect comparable records */}

          {canConnect && (
            <path
              d={linePath}
              fill="none"
              stroke="#0f766e"
              strokeWidth="3"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          )}


          {/* Actual measurement points */}

          {coordinates.map((point) => (
            <g key={point.image_id}>

              <circle
                cx={point.x}
                cy={point.y}
                r={
                  activeImageId === point.image_id
                    ? 8
                    : 5
                }
                fill="#0f766e"
                stroke="#ffffff"
                strokeWidth="2"
                tabIndex={0}
                aria-label={
                  `${formatExaminationDate(
                    point.examination_date
                  )}: ${formatHC(point.hc_mm)}`
                }
                onMouseEnter={() =>
                  setActiveImageId(point.image_id)
                }
                onMouseLeave={() =>
                  setActiveImageId(null)
                }
                onFocus={() =>
                  setActiveImageId(point.image_id)
                }
                onBlur={() =>
                  setActiveImageId(null)
                }
                onClick={() =>
                  setActiveImageId(point.image_id)
                }
                style={{ cursor: "pointer" }}
              >

                <title>
                  {formatExaminationDate(
                    point.examination_date
                  )}
                  {" — "}
                  {formatHC(point.hc_mm)}
                </title>

              </circle>

            </g>
          ))}

        </svg>

      </div>


      {/* Selected chart point details */}

      {activePoint && (
        <div className="fm-exam-chart-selection">

          <strong>
            {formatHC(activePoint.hc_mm)}
          </strong>

          <span>
            {formatExaminationDate(
              activePoint.examination_date
            )}
          </span>

          <span>
            {activePoint.laboratory_name ??
              "Laboratory not recorded"}
          </span>

        </div>
      )}

      <p className="fm-pm-description">

        {points.length === 1
          ? "Additional scans are required for comparison."
          : canConnect
            ? "Recorded AI measurements by scan date."
            : "Measurements are shown individually because the records are not directly comparable."}

        {" "}This is a measurement history,
        not a fetal growth reference chart.

      </p>

    </div>
  );
}


// Main comparison component

export function MeasurementComparison({
  patientId,
  pregnancyId,
  fetusId,
  onBack,
  onOpenScan,
}: MeasurementComparisonProps) {

  const [data, setData] =
    useState<MeasurementComparisonResponse | null>(
      null
    );

  const [loading, setLoading] =
    useState(true);

  const [error, setError] =
    useState("");

  const [revision, setRevision] =
    useState(0);


  // Load actual saved measurements

  useEffect(() => {

    let current = true;

    setLoading(true);
    setError("");
    setData(null);

    examinationApi
      .compare(
        patientId,
        pregnancyId,
        fetusId
      )
      .then((result) => {

        if (!current) return;

        setData(result);

      })
      .catch((err) => {

        if (!current) return;

        setError(errorText(err));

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
    pregnancyId,
    fetusId,
    revision,
  ]);


  const measurements = useMemo(() => {

    return (data?.measurements ?? [])
      .filter(validMeasurement);

  }, [data]);


  const scanCount = new Set(
    measurements.map(
      (item) => item.examination_id
    )
  ).size;


  const laboratoryCount = new Set(
    measurements
      .map(
        (item) =>
          item.laboratory_name
            ?.trim()
            .toLowerCase()
      )
      .filter(Boolean)
  ).size;


  // Use the backend comparison result.
  // Do not invent a growth classification.

  const differenceAvailable =
    data?.difference_mm !== null &&
    data?.difference_mm !== undefined &&
    Number.isFinite(data.difference_mm);


  const history = [...measurements].reverse();


  return (
    <div className="fm-exam-comparison">

      {/* Page heading */}

      <header className="fm-pm-heading">

        <div>

          <button
            type="button"
            className="fm-pm-secondary fm-pm-back"
            onClick={onBack}
          >
            <ArrowLeft size={17} />
            Back to Scan
          </button>

          <h1>Measurement Comparison</h1>

          <p className="fm-pm-description">
            {data?.fetus_label ?? "Baby"} ·
            Head Circumference History
          </p>

        </div>

        <button
          type="button"
          className="fm-pm-secondary"
          disabled={loading}
          onClick={() =>
            setRevision((value) => value + 1)
          }
        >
          <RefreshCw size={17} />
          Refresh
        </button>

      </header>


      {/* Loading */}

      {loading && (
        <section className="fm-pm-card">

          <div
            className="fm-pm-empty"
            role="status"
          >

            <LoaderCircle
              size={30}
              className="fm-spin"
            />

            <p>Loading measurement history...</p>

          </div>

        </section>
      )}


      {/* Error handling */}

      {!loading && error && (
        <section className="fm-pm-card">

          <div
            className="fm-pm-empty"
            role="alert"
          >

            <AlertTriangle size={34} />

            <h3>
              Unable to Load Measurements
            </h3>

            <p>{error}</p>

            <button
              type="button"
              className="fm-pm-secondary"
              onClick={() =>
                setRevision(
                  (value) => value + 1
                )
              }
            >
              Try Again
            </button>

          </div>

        </section>
      )}


      {!loading && !error && data && (
        <>

          {/* Baby information */}

          <section className="fm-pm-card">

            <div className="fm-pm-profile">

              <div className="fm-pm-avatar">
                <Baby size={27} />
              </div>

              <div className="fm-pm-profile-info">

                <h2>{data.fetus_label}</h2>

                <div className="fm-pm-profile-meta">
                  Head Circumference
                  {" · "}
                  {scanCount} measured{" "}
                  {scanCount === 1
                    ? "scan"
                    : "scans"}
                </div>

              </div>

            </div>

          </section>


          {/* Measurement cards */}

          <div className="fm-exam-metrics-grid">

            <div className="fm-exam-metric">

              <Ruler size={23} />

              <small>
                Latest AI Measurement
              </small>

              <strong>
                {formatHC(
                  data.latest_hc_mm
                )}
              </strong>

              <span>
                {measurements.length
                  ? "Latest recorded value"
                  : "No measurement recorded"}
              </span>

            </div>


            <div className="fm-exam-metric">

              <History size={23} />

              <small>
                Previous Recorded Measurement
              </small>

              <strong>
                {formatHC(
                  data.previous_hc_mm
                )}
              </strong>

              <span>
                {data.previous_hc_mm !== null
                  ? "Previous saved AI value"
                  : "No previous measurement"}
              </span>

            </div>


            <div className="fm-exam-metric">

              <Activity size={23} />

              <small>
                Measurement Difference
              </small>

              <strong>

                {differenceAvailable
                  ? formatDifference(
                      data.difference_mm
                    )
                  : "Not Available"}

              </strong>

              <span>

                {differenceAvailable
                  ? "Recorded value difference"
                  : "Comparable scans required"}

              </span>

            </div>

          </div>


          {/* Saved record statistics */}

          <div className="fm-pm-summary-grid">

            <section className="fm-pm-card">

              <div className="fm-pm-summary">

                <div className="fm-pm-icon">
                  <CalendarDays size={22} />
                </div>

                <div>

                  <small>Measured Scans</small>

                  <strong>{scanCount}</strong>

                </div>

              </div>

            </section>


            <section className="fm-pm-card">

              <div className="fm-pm-summary">

                <div className="fm-pm-icon">
                  <Building2 size={22} />
                </div>

                <div>

                  <small>
                    Recorded Laboratories
                  </small>

                  <strong>
                    {laboratoryCount}
                  </strong>

                </div>

              </div>

            </section>

          </div>


          {/* Date-wise measurement chart */}

          <section className="fm-pm-card">

            <div className="fm-pm-section-heading">

              <div className="fm-pm-icon">

                <ChartNoAxesCombined size={23} />

              </div>

              <div>

                <h2>
                  Measurement History
                </h2>

                <p>
                  Head circumference by scan date
                </p>

              </div>

            </div>

            <MeasurementChart
              measurements={measurements}
            />

            {measurements.length > 0 && (
              <p className="fm-pm-description">
                Experimental AI measurements.
                Clinical validation pending.
              </p>
            )}

          </section>


          {/* Measurement records table */}

          <section className="fm-pm-card">

            <div className="fm-pm-section-heading">

              <div className="fm-pm-icon">

                <History size={23} />

              </div>

              <div>

                <h2>Previous Measurements</h2>

                <p>
                  {measurements.length} saved{" "}
                  {measurements.length === 1
                    ? "measurement"
                    : "measurements"}
                </p>

              </div>

            </div>


            {!history.length ? (

              <div className="fm-pm-empty">

                <History size={34} />

                <h3>No Measurement History</h3>

                <p>
                  Measurements will appear when
                  available for this baby.
                </p>

              </div>

            ) : (

              <div className="fm-pm-table-wrap">

                <table className="fm-pm-table">

                  <thead>

                    <tr>
                      <th>Scan Date</th>
                      <th>Scan ID</th>
                      <th>Gestational Age</th>
                      <th>Laboratory / Hospital</th>
                      <th>AI HC</th>

                      {onOpenScan && (
                        <th>Action</th>
                      )}

                    </tr>

                  </thead>

                  <tbody>

                    {history.map((point) => (

                      <tr key={point.image_id}>

                        <td>
                          {formatExaminationDate(
                            point.examination_date
                          )}
                        </td>

                        <td>
                          {point.study_code}
                        </td>

                        <td>

                          {formatGestationalAge(
                            point.gestational_age
                          )}

                          {point.gestational_age &&
                            !point.gestational_age
                              .dating_confirmed && (

                              <small className="fm-exam-table-note">
                                {" "}Provisional
                              </small>

                          )}

                        </td>

                        <td>
                          {point.laboratory_name ??
                            "Not Recorded"}
                        </td>

                        <td>

                          <strong>
                            {formatHC(point.hc_mm)}
                          </strong>

                        </td>

                        {onOpenScan && (

                          <td>

                            <button
                              type="button"
                              className="fm-pm-secondary"
                              onClick={() =>
                                onOpenScan(
                                  point.examination_id,
                                  point.image_id
                                )
                              }
                            >

                              <Eye size={16} />
                              View Scan

                            </button>

                          </td>

                        )}

                      </tr>

                    ))}

                  </tbody>

                </table>

              </div>

            )}

          </section>

        </>
      )}

    </div>
  );
}
