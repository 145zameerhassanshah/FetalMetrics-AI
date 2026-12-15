import base64
import json
import uuid
from pathlib import Path
from typing import Callable, Awaitable
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from backend.database.sqlite import database
from .schemas import StudyCreate
from .repository import STORAGE, now, init_study_tables, study_or_404, analysis_or_404, serialize_analysis

MAX_UPLOAD = 10 * 1024 * 1024

def create_studies_router(
    inference: Callable[..., Awaitable[dict]],
):
    router = APIRouter(
        prefix="/api/v1/studies",
        tags=["Research Studies"],
    )

    @router.post("", status_code=201)
    def create_study(payload: StudyCreate):
        init_study_tables()

        study_id = str(uuid.uuid4())
        timestamp = now()

        with database() as con:
            con.execute("BEGIN IMMEDIATE")
            existing = con.execute(
                "SELECT id FROM studies WHERE study_code = ?",
                (payload.study_code,),
            ).fetchone()

            if existing:
                raise HTTPException(
                    409,
                    "Study code already exists",
                )

            con.execute("""
                INSERT INTO studies (
                    id, study_code,
                    created_at, updated_at, status
                )
                VALUES (?, ?, ?, ?, 'active')
            """, (
                study_id,
                payload.study_code,
                timestamp,
                timestamp,
            ))

        return {
            "id": study_id,
            "study_code": payload.study_code,
            "status": "active",
            "created_at": timestamp,
        }

    @router.get("")
    def list_studies(
        include_archived: bool = False,
    ):
        init_study_tables()

        with database() as con:
            rows = con.execute("""
                SELECT
                    s.*,
                    COUNT(a.id) AS analysis_count
                FROM studies s
                LEFT JOIN study_analyses a
                    ON a.study_id = s.id
                WHERE (? = 1 OR s.status = 'active')
                  AND NOT EXISTS (
                      SELECT 1 FROM examination_links e
                      WHERE e.study_id = s.id
                  )
                GROUP BY s.id
                ORDER BY s.created_at DESC
                LIMIT 200
            """, (int(include_archived),)).fetchall()

            return {
                "studies": [dict(r) for r in rows],
                "research_only": True,
            }

    @router.get("/{study_id}")
    def get_study(study_id: str):
        init_study_tables()

        with database() as con:
            study = study_or_404(con, study_id)

            rows = con.execute("""
                SELECT a.*
                FROM study_analyses a
                WHERE a.study_id = ?
                  AND NOT EXISTS (
                      SELECT 1 FROM examination_links e
                      WHERE e.study_id = a.study_id
                  )
                ORDER BY a.created_at DESC
            """, (study_id,)).fetchall()

        return {
            "study": study,
            "analyses": [
                serialize_analysis(dict(r))
                for r in rows
            ],
        }

    @router.patch("/{study_id}/archive")
    def archive_study(study_id: str):
        init_study_tables()

        with database() as con:
            con.execute("BEGIN IMMEDIATE")
            study_or_404(con, study_id)

            con.execute("""
                UPDATE studies
                SET status = 'archived',
                    updated_at = ?
                WHERE id = ?
                  AND NOT EXISTS (
                      SELECT 1 FROM examination_links e
                      WHERE e.study_id = studies.id
                  )
            """, (now(), study_id))

        return {
            "id": study_id,
            "status": "archived",
        }

    @router.post("/{study_id}/analyze", status_code=201)
    async def analyze_study(
        study_id: str,
        file: UploadFile = File(...),
        pixel_size_mm: float = Form(...),
    ):
        init_study_tables()

        with database() as con:
            study = study_or_404(con, study_id)

            if study["status"] != "active":
                raise HTTPException(
                    409,
                    "Cannot analyze an archived study",
                )

        # Reuse the existing B1 inference function.
        # It validates file format, calibration and size.
        result = await inference(
            file=file,
            pixel_size_mm=pixel_size_mm,
        )

        await file.seek(0)
        image_bytes = await file.read(MAX_UPLOAD + 1)

        if len(image_bytes) > MAX_UPLOAD:
            raise HTTPException(
                413,
                "Image exceeds 10 MB",
            )

        if not image_bytes:
            raise HTTPException(
                422,
                "Empty image",
            )

        analysis_id = str(uuid.uuid4())
        folder = (STORAGE / study_id).resolve()
        if folder.parent != STORAGE.resolve():
            raise HTTPException(404, "Research study not found.")
        folder.mkdir(parents=True, exist_ok=True)

        suffix = (
            ".png"
            if file.content_type == "image/png"
            else ".jpg"
        )

        original_path = folder / f"{analysis_id}{suffix}"
        overlay_path = folder / f"{analysis_id}_overlay.png"

        overlay_encoded = result.get("overlay_base64")
        saved_files = []

        # Save only after successful inference/validation.
        try:
            original_path.write_bytes(image_bytes)
            saved_files.append(original_path)

            if overlay_encoded:
                overlay_path.write_bytes(
                    base64.b64decode(
                        overlay_encoded,
                        validate=True,
                    )
                )
                saved_files.append(overlay_path)

            compact_result = {
                k: v
                for k, v in result.items()
                if k != "overlay_base64"
            }

            with database() as con:
                con.execute("BEGIN IMMEDIATE")
                study = study_or_404(con, study_id)
                if study["status"] != "active":
                    raise HTTPException(409, "Cannot analyze an archived study")

                con.execute("""
                    INSERT INTO study_analyses (
                        id,
                        study_id,
                        created_at,
                        image_path,
                        overlay_path,
                        model_code,
                        result_status,
                        hc_mm,
                        pixel_size_mm,
                        image_width,
                        image_height,
                        result_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    analysis_id,
                    study_id,
                    now(),
                    str(original_path),
                    str(overlay_path)
                        if overlay_encoded else None,
                    result.get("model", "B1"),
                    result["status"],
                    result.get("hc_mm"),
                    pixel_size_mm,
                    result.get("image_width"),
                    result.get("image_height"),
                    json.dumps(compact_result),
                ))

                con.execute("""
                    UPDATE studies
                    SET updated_at = ?
                    WHERE id = ?
                """, (now(), study_id))

        except Exception:
            for path in saved_files:
                path.unlink(missing_ok=True)
            raise

        return {
            "study_id": study_id,
            "analysis_id": analysis_id,
            **result,
        }

    @router.get("/{study_id}/analyses/{analysis_id}")
    def get_analysis(study_id: str, analysis_id: str):
        init_study_tables()

        with database() as con:
            row = analysis_or_404(
                con, study_id, analysis_id
            )

        return serialize_analysis(row)

    @router.get(
        "/{study_id}/analyses/{analysis_id}/overlay"
    )
    def get_overlay(study_id: str, analysis_id: str):
        init_study_tables()

        with database() as con:
            row = analysis_or_404(
                con, study_id, analysis_id
            )

        path_value = row["overlay_path"]

        if not path_value:
            raise HTTPException(
                404,
                "Overlay not available",
            )

        path = Path(path_value).resolve()
        expected_folder = (STORAGE / study_id).resolve()
        if expected_folder.parent != STORAGE.resolve() or path.parent != expected_folder:
            raise HTTPException(404, "Overlay not available")

        if not path.is_file():
            raise HTTPException(
                404,
                "Overlay file is missing",
            )

        return FileResponse(
            path,
            media_type="image/png",
            filename=f"{analysis_id}_overlay.png",
            headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
        )

    @router.post("/automatic", status_code=201)
    async def automatic_analysis(
        file: UploadFile = File(...),
        study_id: str | None = Form(None),
    ):
        from backend.ai.calibration import resolve_scale
        from starlette.concurrency import run_in_threadpool

        if study_id is not None:
            with database() as con:
                study = study_or_404(con, study_id)
                if study["status"] != "active":
                    raise HTTPException(409, "Cannot analyze an archived study")

        content = await file.read(MAX_UPLOAD + 1)
        if not content:
            raise HTTPException(422, "Image is empty.")
        if len(content) > MAX_UPLOAD:
            raise HTTPException(413, "Image exceeds 10 MB.")
        if file.content_type not in {"image/png", "image/jpeg"}:
            raise HTTPException(415, "Choose a PNG or JPEG image.")
        scale = await run_in_threadpool(resolve_scale, content)
        await file.seek(0)
        created = study_id is None
        if created:
            record = create_study(StudyCreate(study_code="FM-" + uuid.uuid4().hex[:16].upper()))
            study_id = record["id"]
        try:
            return await analyze_study(study_id, file, scale)
        except Exception:
            if created:
                with database() as con:
                    con.execute("""
                        DELETE FROM studies
                        WHERE id = ?
                          AND NOT EXISTS (
                              SELECT 1 FROM study_analyses a
                              WHERE a.study_id = studies.id
                          )
                          AND NOT EXISTS (
                              SELECT 1 FROM examination_links e
                              WHERE e.study_id = studies.id
                          )
                    """, (study_id,))
            raise

    @router.get("/{study_id}/analyses/{analysis_id}/original")
    def get_original(study_id: str, analysis_id: str):
        init_study_tables()
        with database() as con:
            row = analysis_or_404(con, study_id, analysis_id)
        path = Path(row["image_path"]).resolve()
        expected_folder = (STORAGE / study_id).resolve()
        if (expected_folder.parent != STORAGE.resolve()
                or path.parent != expected_folder or not path.is_file()):
            raise HTTPException(404, "Original image unavailable.")
        return FileResponse(path, media_type="image/png" if path.suffix.lower() == ".png" else "image/jpeg", headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})

    return router
