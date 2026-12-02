from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import doctors, communication_logs
from app.core.config import settings

app = FastAPI(title="Doctor Outreach Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}


app.include_router(doctors.router)
app.include_router(communication_logs.router)

# Dependency overrides for testing
from app.database.session import get_db as _get_db
app.dependency_overrides[_get_db] = lambda: None  # placeholder; tests will override per-test
