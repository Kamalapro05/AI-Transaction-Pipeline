from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import time
from app.api.endpoints import jobs

app = FastAPI(
    title="AI Transaction Pipeline",
    description="Backend API for processing and analyzing financial transactions.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "healthy", "timestamp": time.time()}

app.include_router(jobs.router, prefix="/jobs", tags=["Jobs"])