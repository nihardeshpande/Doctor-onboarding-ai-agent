from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes.outreach.__init__ import router as outreach_router
from app.api.routes.registration import router as registration_router
from app.api.routes.webhooks import router as webhooks_router
from app.api.routes.doctors import router as doctors_router

app = FastAPI(title="Doctor Outreach Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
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


app.include_router(outreach_router)
app.include_router(registration_router)
app.include_router(webhooks_router)
app.include_router(doctors_router)