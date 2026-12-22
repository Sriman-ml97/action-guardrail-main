import logging
import subprocess
import sys

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.logging import setup_logging
from app.core.middleware import RequestIDMiddleware, RateLimitMiddleware, SecurityHeadersMiddleware
from app.core.metrics import metrics, MetricsMiddleware
from app.core.ready import readiness
from evaluator.evaluator import configure_internal_domains
from app.services.guardrail_service import GuardrailService
from app.database.database import init_database, dispose_database, get_session_factory
from app.repositories.policy_repository import PolicyRepository
from app.api.routes import health, actions, policies, audit, hitl, agent
from app.api.routes import analytics as analytics_route
from app.api.routes import notifications as notifications_route
from app.api.routes import activity as activity_route
from app.api.routes import system_config as system_config_route
from app.api.routes import tools as tools_route
from app.api.routes import security as security_route
from app.api.routes import demo as demo_route
from app.auth.auth import router as auth_router
from app.agent.agent import AgentService

guardrail_service: GuardrailService | None = None
agent_service: AgentService | None = None

setup_logging(settings.log_level)
logger = logging.getLogger("action-guardrails")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Action Guardrails API",
        description="Policy-based guardrail system for AI agent actions. "
                    "Provides evaluation, execution control, audit logging, "
                    "human-in-the-loop approval, and policy management.",
        version=settings.app_version,
        docs_url="/docs",
        redoc_url="/redoc",
        swagger_ui_init_params={"persistAuthorization": True},
        contact={
            "name": "Action Guardrails Team",
            "url": "https://github.com/anomalyco/action-guardrail",
        },
        license_info={
            "name": "MIT",
        },
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(MetricsMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    if settings.rate_limit_enabled:
        app.add_middleware(
            RateLimitMiddleware,
            max_requests=settings.rate_limit_requests,
            window_seconds=settings.rate_limit_window_seconds,
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        req_id = getattr(request.state, "request_id", "unknown")
        logger.exception("Unhandled exception: request_id=%s error=%s", req_id, exc)
        return JSONResponse(
            status_code=500,
            content={
                "error": "internal_error",
                "message": "An unexpected error occurred",
                "request_id": req_id,
            },
        )

    @app.on_event("startup")
    async def startup():
        global guardrail_service, agent_service

        guardrail_service = GuardrailService()
        agent_service = AgentService(guardrail_service)
        configure_internal_domains(settings.internal_email_domains.split(","))

        readiness.policy_engine = f"loaded ({len(guardrail_service.policies)} policies)"

        logger.info(
            "Guardrail service initialized",
            extra={"policies": len(guardrail_service.policies)},
        )

        if settings.database_url:
            try:
                init_database()
                readiness.database = "connected"

                # Run Alembic migrations to ensure database schema is initialized and up-to-date
                result = subprocess.run(
                    [sys.executable, "-m", "alembic", "upgrade", "head"],
                    capture_output=True, text=True, cwd="."
                )
                if result.returncode == 0:
                    logger.info("Database migrations applied successfully")
                else:
                    logger.warning("Migration output: %s", result.stdout + result.stderr)

                factory = get_session_factory()
                async with factory() as db:
                    # In production/serverless, prevent multiple cold-start instances
                    # from dropping and re-inserting policies simultaneously (avoiding locks/deadlocks).
                    from sqlalchemy import select
                    from app.models.policy import PolicyModel
                    db_policies_res = await db.execute(select(PolicyModel))
                    db_policies = db_policies_res.scalars().all()
                    if not db_policies:
                        logger.info("No policies found in database. Initializing policies from YAML...")
                        db_policies = await PolicyRepository.reload(db)
                    else:
                        logger.info("Loaded %d policies from database", len(db_policies))
                    
                    guardrail_service.set_policies_from_db(db_policies)

                    # Seed default admin user on startup if no users exist
                    from app.models.user import User
                    from app.services.auth_service import AuthService
                    db_users_res = await db.execute(select(User))
                    db_users = db_users_res.scalars().all()
                    if not db_users:
                        logger.info("No users found in database. Seeding default admin user...")
                        await AuthService.register(
                            db,
                            username="admin",
                            email="admin@example.com",
                            password="password",
                            role="admin"
                        )
                        logger.info("Default admin user seeded successfully")

                logger.info("Database initialized and policies/users loaded")
            except Exception as e:
                readiness.database = f"error: {e}"
                logger.warning("Database unavailable — running without persistence: %s", e)
        else:
            readiness.database = "not_configured"
            logger.info("No DATABASE_URL set — running without persistence")

        logger.info("Application startup complete", extra={"env": settings.app_env})

    @app.on_event("shutdown")
    async def shutdown():
        await dispose_database()
        logger.info("Database engine disposed")

    app.include_router(health.router)
    app.include_router(auth_router)
    app.include_router(actions.router)
    app.include_router(policies.router)
    app.include_router(audit.router)
    app.include_router(hitl.router)
    app.include_router(agent.router)
    app.include_router(analytics_route.router)
    app.include_router(notifications_route.router)
    app.include_router(activity_route.router)
    app.include_router(system_config_route.router)
    app.include_router(tools_route.router)
    app.include_router(security_route.router)
    app.include_router(demo_route.router)

    return app


app = create_app()
