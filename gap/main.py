from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from gap.api.health import router as health_router
from gap.api.tasks import router as tasks_router
from gap.config import settings

app = FastAPI(title="Resume Gap Analysis API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api")
app.include_router(tasks_router, prefix="/api")
