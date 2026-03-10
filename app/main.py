"""FastAPI entrypoint configuring routes and metadata."""

from __future__ import annotations

from fastapi import FastAPI

from app.api.routes import router as api_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="Compliance Intelligence Agents",
        version="0.1.0",
        summary="LangChain-powered agents for compliance gap detection, evidence validation, and risk discovery.",
    )
    app.include_router(api_router)
    return app


app = create_app()
