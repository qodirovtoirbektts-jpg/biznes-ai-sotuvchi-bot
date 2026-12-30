from aiogram import Router

from bot.handlers.admin import router as admin_router
from bot.handlers.common import router as common_router
from bot.handlers.quiz import router as quiz_router


def setup_routers() -> Router:
    main_router = Router()
    # quiz birinchi: common ichidagi umumiy fallback oxirida qolishi kerak
    main_router.include_router(admin_router)
    main_router.include_router(quiz_router)
    main_router.include_router(common_router)
    return main_router
