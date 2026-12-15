import math

from .database import database


def percentile(values, percentage):
    values = sorted(values)

    if not values:
        return None

    position = (len(values) - 1) * percentage / 100
    low = math.floor(position)
    high = math.ceil(position)

    if low == high:
        return values[low]

    weight = position - low
    return values[low] * (1 - weight) + values[high] * weight


def summarize_predictions(rows):
    successful = [
        row for row in rows
        if row["status"] == "ok"
        and row["absolute_error_mm"] is not None
        and row["dice"] is not None
    ]

    errors = [float(r["absolute_error_mm"]) for r in successful]
    dices = [float(r["dice"]) for r in successful]
    n = len(successful)

    return {
        "cases": len(rows),
        "successful": n,
        "failures": len(rows) - n,
        "mean_dice": sum(dices) / n if n else None,
        "hc_mae_mm": sum(errors) / n if n else None,
        "hc_median_ae_mm": percentile(errors, 50),
        "hc_p95_ae_mm": percentile(errors, 95),
        "hc_max_ae_mm": max(errors) if errors else None,
        "errors_gt_10mm": sum(x > 10 for x in errors),
        "errors_gt_20mm": sum(x > 20 for x in errors),
    }


def list_experiments():
    with database() as con:
        experiments = con.execute(
            "SELECT * FROM experiments ORDER BY id ASC"
        ).fetchall()

        result = []

        for exp in experiments:
            rows = con.execute(
                "SELECT * FROM predictions WHERE experiment_id = ?",
                (exp["id"],)
            ).fetchall()

            result.append({
                "id": exp["id"],
                "code": exp["code"],
                "model_name": exp["model_name"],
                "dataset_name": exp["dataset_name"],
                "dataset_split": exp["dataset_split"],
                "epochs": exp["epochs"],
                "imported_at": exp["imported_at"],
                "source_sha256": exp["source_sha256"],
                "checkpoint_sha256": exp["checkpoint_sha256"],
                "metrics": summarize_predictions(rows),
            })

        return result


def get_worst_cases(code, limit=10):
    with database() as con:
        exp = con.execute(
            "SELECT id FROM experiments WHERE code = ?",
            (code,)
        ).fetchone()

        if exp is None:
            return None

        rows = con.execute("""
            SELECT filename, reference_hc_mm,
                   predicted_hc_mm, absolute_error_mm,
                   dice, status
            FROM predictions
            WHERE experiment_id = ?
            ORDER BY absolute_error_mm DESC
            LIMIT ?
        """, (exp["id"], limit)).fetchall()

        return [dict(row) for row in rows]


def compare_experiments(baseline, candidate):
    with database() as con:
        a = con.execute(
            "SELECT id FROM experiments WHERE code = ?",
            (baseline,)
        ).fetchone()

        b = con.execute(
            "SELECT id FROM experiments WHERE code = ?",
            (candidate,)
        ).fetchone()

        if not a or not b:
            return None

        rows = con.execute("""
            SELECT p1.reference_hc_mm AS ref_a,
                   p2.reference_hc_mm AS ref_b,
                   p1.absolute_error_mm AS error_a,
                   p2.absolute_error_mm AS error_b,
                   p1.status AS status_a,
                   p2.status AS status_b
            FROM predictions p1
            JOIN predictions p2 ON p1.filename = p2.filename
            WHERE p1.experiment_id = ?
              AND p2.experiment_id = ?
        """, (a["id"], b["id"])).fetchall()

        if not rows:
            return None

        paired = []

        for row in rows:
            if not math.isclose(
                row["ref_a"], row["ref_b"], abs_tol=0.001
            ):
                raise ValueError("Reference HC mismatch")

            if (
                row["status_a"] == "ok"
                and row["status_b"] == "ok"
                and row["error_a"] is not None
                and row["error_b"] is not None
            ):
                paired.append(row)

        if not paired:
            return None

        improvements = [
            row["error_a"] - row["error_b"]
            for row in paired
        ]

        return {
            "baseline": baseline,
            "candidate": candidate,
            "paired_cases": len(paired),
            "improved_cases": sum(x > 0 for x in improvements),
            "worsened_cases": sum(x < 0 for x in improvements),
            "unchanged_cases": sum(x == 0 for x in improvements),
            "mean_error_reduction_mm": (
                sum(improvements) / len(improvements)
            ),
        }
