import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import router
from app.core.config import settings
from app.core.exceptions import GitHubError, InvalidRepoUrlError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(
    title="ReadmeAI API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(InvalidRepoUrlError)
async def invalid_repo_handler(request: Request, exc: InvalidRepoUrlError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(GitHubError)
async def github_error_handler(request: Request, exc: GitHubError) -> JSONResponse:
    status = exc.status_code if exc.status_code in (404, 429) else 502
    return JSONResponse(status_code=status, content={"detail": str(exc)})


app.include_router(router, prefix="/api")


@app.get("/health")
async def health_check() -> dict:
    return {"status": "ok"}
