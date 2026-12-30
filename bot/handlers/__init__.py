from aiogram import Router

from bot.handlers.admin import router as admin_router
from bot.handlers.common import router as common_router
from bot.handlers.group import router as group_router
from bot.handlers.pay import router as pay_router
from bot.handlers.quiz import router as quiz_router
from bot.handlers.tests import router as tests_router


def setup_routers() -> Router:
    main_router = Router()
    # tartib muhim: umumiy matn (common) eng oxirida
    main_router.include_router(admin_router)
    main_router.include_router(group_router)
    main_router.include_router(pay_router)
    main_router.include_router(quiz_router)
    main_router.include_router(tests_router)
    main_router.include_router(common_router)
    return main_router
