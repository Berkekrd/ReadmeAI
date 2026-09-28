from fastapi import APIRouter

from app.api.routes.generate import router as generate_router

router = APIRouter()
router.include_router(generate_router, prefix="/generate", tags=["generate"])
