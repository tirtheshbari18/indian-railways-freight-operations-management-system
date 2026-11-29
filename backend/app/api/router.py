from fastapi import APIRouter

from app.api.routes import (
    auth,
    consignments,
    dashboard,
    dfc_trains,
    documents_reports,
    fleet,
    imports_audit_users,
    locomotives,
    master_data,
    wagon_types,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(master_data.router)
api_router.include_router(fleet.router)
api_router.include_router(consignments.router)
api_router.include_router(documents_reports.router)
api_router.include_router(imports_audit_users.router)
api_router.include_router(locomotives.router)
api_router.include_router(wagon_types.router)
api_router.include_router(dfc_trains.router)
