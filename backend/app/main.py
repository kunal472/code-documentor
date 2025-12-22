"""
FastAPI Application Entry Point
Initializes the application with all middleware and routes.
"""
from fastapi import FastAPI
from contextlib import asynccontextmanager
import logging
import os

from app.config.settings import get_settings
from app.middleware.cors import setup_cors
from app.middleware.error_handler import setup_error_handlers
from app.middleware.rate_limiter import init_rate_limiter
from app.api.v1.routes import health

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    Handles startup and shutdown events.
    """
    # Startup
    settings = get_settings()
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")

    # Initialize rate limiter
    init_rate_limiter(
        max_concurrent=settings.MAX_CONCURRENT_LLM_CALLS,
        pro_rpm=settings.GEMINI_PRO_RPM,
        pro_rpd=settings.GEMINI_PRO_RPD,
        flash_rpm=settings.GEMINI_FLASH_RPM,
        flash_rpd=settings.GEMINI_FLASH_RPD
    )
    logger.info("Rate limiter initialized")

    # Ensure temp_repos directory exists
    os.makedirs(settings.TEMP_REPOS_DIR, exist_ok=True)
    logger.info(f"Temporary storage directory: {settings.TEMP_REPOS_DIR}")

    yield

    # Shutdown
    logger.info("Shutting down application")


def create_application() -> FastAPI:
    """
    Application factory.
    Creates and configures the FastAPI application.
    """
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
        lifespan=lifespan
    )

    # Setup middleware
    setup_cors(app, settings)
    setup_error_handlers(app)

    # Register routes
    app.include_router(health.router, prefix="/api/v1")

    # Import analysis routes
    from app.api.v1.routes import analysis
    app.include_router(analysis.router, prefix="/api/v1")

    # Import generation routes
    from app.api.v1.routes import generation_routes
    app.include_router(generation_routes.router, prefix="/api/v1")

    logger.info("Application configured successfully")
    return app


# Create app instance
app = create_application()


if __name__ == "__main__":
    import uvicorn
    settings = get_settings()

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )