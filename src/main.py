"""Main FastAPI application entry point."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from config.settings import settings
import structlog

# Initialize structured logging
logger = structlog.get_logger()

# Create FastAPI app
app = FastAPI(
    title="Self-Improving Prompt Optimization API",
    description="CI/CD for prompts - versioned, testable, self-improving prompt management",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info("Starting application", environment=settings.ENVIRONMENT)


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Shutting down application")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Self-Improving Prompt Optimization API",
        "version": "0.1.0",
        "docs": "/docs",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


# Import and include routers
from src.api import prompts, evaluations, improvements, inference, transparency
app.include_router(prompts.router, prefix=settings.API_PREFIX)
app.include_router(evaluations.router, prefix=settings.API_PREFIX)
app.include_router(improvements.router, prefix=settings.API_PREFIX)
app.include_router(inference.router, prefix=settings.API_PREFIX)
app.include_router(transparency.router, prefix=settings.API_PREFIX)

