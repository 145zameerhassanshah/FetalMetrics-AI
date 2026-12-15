"""List staff use case."""
from backend.database.sqlite import database

def list_staff(user):
    with database() as con:
        rows=con.execute('SELECT id,full_name,email,role,active,created_at FROM users WHERE organization_id=? ORDER BY full_name,id',(user.organization_id,)).fetchall()
        return {'staff':[{**dict(r),'active':bool(r['active'])} for r in rows]}
