"""List audit use case."""
from backend.database.sqlite import database

def list_audit(offset, limit, user):
    with database() as con:
        total=con.execute('SELECT COUNT(*) FROM audit_logs WHERE organization_id=?',(user.organization_id,)).fetchone()[0]
        rows=con.execute("""SELECT a.id, a.action, a.resource_type, a.created_at,
                    COALESCE(u.full_name, 'Account unavailable') AS actor_name
                    FROM audit_logs a LEFT JOIN users u ON u.id=a.user_id AND u.organization_id=a.organization_id
                    WHERE a.organization_id=? ORDER BY a.created_at DESC, a.id DESC LIMIT ? OFFSET ?""",
                    (user.organization_id,limit,offset)).fetchall()
        return {'total':total,'items':[dict(r) for r in rows]}
