from datetime import date, timedelta

from backend.database.sqlite import database


def get_overview(organization_id: str, days: int = 7):

    today = date.today()
    start_date = today - timedelta(days=days - 1)

    with database() as con:

        patients = con.execute("""
            SELECT
                COUNT(*) AS total,
                COUNT(
                    CASE WHEN status = 'active' THEN 1 END
                ) AS active
            FROM patients
            WHERE organization_id = ?
        """, (organization_id,)).fetchone()

        pregnancies = con.execute("""
            SELECT COUNT(*) AS total
            FROM pregnancies g
            JOIN patients p ON p.id = g.patient_id
            WHERE p.organization_id = ?
              AND p.status = 'active'
              AND g.status = 'active'
        """, (organization_id,)).fetchone()

        scans = con.execute("""
            SELECT COUNT(*) AS total
            FROM examination_links e
            JOIN fetuses f ON f.id = e.fetus_id
            JOIN pregnancies g ON g.id = f.pregnancy_id
            JOIN patients p ON p.id = g.patient_id
            JOIN studies s ON s.id = e.study_id
            WHERE p.organization_id = ?
              AND s.status = 'active'
        """, (organization_id,)).fetchone()

        activity = con.execute("""
            SELECT
                e.examination_date AS date,
                COUNT(*) AS total
            FROM examination_links e
            JOIN fetuses f ON f.id = e.fetus_id
            JOIN pregnancies g ON g.id = f.pregnancy_id
            JOIN patients p ON p.id = g.patient_id
            JOIN studies s ON s.id = e.study_id
            WHERE p.organization_id = ?
              AND e.examination_date BETWEEN ? AND ?
              AND s.status = 'active'
            GROUP BY e.examination_date
            ORDER BY e.examination_date
        """, (
            organization_id,
            start_date.isoformat(),
            today.isoformat(),
        )).fetchall()

        # The queue counts images, not patients or examinations. Match workflow.queue.
        pending_reviews = con.execute("""
            SELECT COUNT(*) FROM examination_images i
            JOIN examination_links e ON e.study_id=i.study_id
            JOIN studies s ON s.id=e.study_id
            JOIN fetuses f ON f.id=e.fetus_id
            JOIN pregnancies g ON g.id=f.pregnancy_id
            JOIN patients p ON p.id=g.patient_id
            WHERE p.organization_id=? AND p.status='active'
              AND g.status='active' AND s.status='active'
              AND i.analysis_status NOT IN ('pending','processing')
              AND NOT EXISTS (SELECT 1 FROM examination_reviews r
                WHERE r.image_id=i.id AND r.image_revision=i.updated_at)
        """, (organization_id,)).fetchone()[0]
        saved_reports = con.execute("""
            SELECT COUNT(DISTINCT r.study_id) FROM examination_reports r
            JOIN examination_links e ON e.study_id=r.study_id
            JOIN studies s ON s.id=e.study_id
            JOIN fetuses f ON f.id=e.fetus_id
            JOIN pregnancies g ON g.id=f.pregnancy_id
            JOIN patients p ON p.id=g.patient_id
            WHERE p.organization_id=? AND s.status='active'
        """, (organization_id,)).fetchone()[0]
        recent_scans = con.execute("""
            SELECT s.id, s.study_code, p.full_name, p.patient_code,
                   f.label AS baby, e.examination_date,
                   (SELECT COUNT(*) FROM examination_images i WHERE i.study_id=s.id) AS image_count
            FROM examination_links e JOIN studies s ON s.id=e.study_id
            JOIN fetuses f ON f.id=e.fetus_id
            JOIN pregnancies g ON g.id=f.pregnancy_id
            JOIN patients p ON p.id=g.patient_id
            WHERE p.organization_id=? AND s.status='active'
            ORDER BY e.examination_date DESC, s.id DESC LIMIT 8
        """, (organization_id,)).fetchall()

        recent_patients = con.execute("""
            SELECT
                id,
                patient_code,
                full_name,
                status,
                created_at
            FROM patients
            WHERE organization_id = ?
            ORDER BY created_at DESC
            LIMIT 5
        """, (organization_id,)).fetchall()

    activity_map = {
        row["date"]: row["total"]
        for row in activity
    }

    daily_activity = []

    for offset in range(days):

        day = (
            start_date + timedelta(days=offset)
        ).isoformat()

        daily_activity.append({
            "date": day,
            "total": activity_map.get(day, 0),
        })

    return {
        "total_patients": patients["total"],
        "active_patients": patients["active"],
        "active_pregnancies": pregnancies["total"],
        "total_scans": scans["total"],
        "today_scans": daily_activity[-1]["total"],
        "pending_reviews": pending_reviews,
        "saved_reports": saved_reports,
        "recent_scans": [dict(row) for row in recent_scans],
        "activity": daily_activity,
        "recent_patients": [
            dict(row) for row in recent_patients
        ],
    }