"""Patient module: audit."""
import time
import uuid

def audit(
    con,
    user,
    action,
    resource_id,
    resource="patient",
):

    con.execute(
        """
        INSERT INTO audit_logs (
            id,
            organization_id,
            user_id,
            action,
            resource_type,
            resource_id,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            str(uuid.uuid4()),
            user.organization_id,
            user.id,
            action,
            resource,
            resource_id,
            int(time.time()),
        ),
    )
