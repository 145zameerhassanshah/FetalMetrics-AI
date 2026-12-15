"""Required public API routes for the installed workspace version."""
REQUIRED_ROUTES = {
    "/api/v1/access": {"get"},
    "/api/v1/notifications": {"get"},
    "/api/v1/backups": {"get"},
    "/api/v1/assistant/answer": {"post"},
    '/api/v1/auth/login': {'post'},
    '/api/v1/auth/logout': {'post'},
    '/api/v1/auth/me': {'get'},
    '/api/v1/auth/setup-status': {'get'},
    '/api/v1/auth/register': {'post'},
    '/api/v1/auth/reset-password': {'post'},
    '/api/v1/examinations': {'get', 'post'},
    '/api/v1/reviews/{examination_id}/{image_id}': {'get', 'post'},
    '/api/v1/workflow/queue': {'get'},
    '/api/v1/workflow/reports/{scan_id}': {'get', 'post'},
    '/api/v1/staff': {'get', 'post'},
    '/api/v1/staff/audit': {'get'},
    '/api/v1/dashboard/overview': {'get'},
    '/api/v1/patients': {'get', 'post'},
}

def missing_routes(app):
    paths = app.openapi()['paths']
    return [f'{method.upper()} {path}' for path, methods in REQUIRED_ROUTES.items()
            for method in sorted(methods) if method not in paths.get(path, {})]
