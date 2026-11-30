from fastapi import APIRouter

from backend.app.api.ai import router as ai_router
from backend.app.api.analytics import router as analytics_router
from backend.app.api.auth import router as auth_router
from backend.app.api.business_kpi import router as business_kpi_router
from backend.app.api.campaign import router as campaign_router
from backend.app.api.client import router as client_router
from backend.app.api.company import router as company_router
from backend.app.api.department import router as department_router
from backend.app.api.employee import router as employee_router
from backend.app.api.health import router as health_router
from backend.app.api.ml import router as ml_router
from backend.app.api.project import router as project_router
from backend.app.api.system import router as system_router

router = APIRouter(
    prefix="/api/v1",
)


router.include_router(health_router)
router.include_router(auth_router)
router.include_router(company_router)
router.include_router(department_router)
router.include_router(employee_router)
router.include_router(business_kpi_router)
router.include_router(client_router)
router.include_router(project_router)
router.include_router(campaign_router)
router.include_router(analytics_router)
router.include_router(ai_router)
router.include_router(ml_router)
router.include_router(system_router)
