from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from google.genai import errors

from app.agent import triage_message
from app.config import settings
from app.models import HealthResponse, TriageDecision, TriageRequest


app = FastAPI(
    title="SafeCare Agent API",
    description="LLM-based care-navigation backend for the Phase 2 course prototype.",
    version="0.3.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(mode="demo" if settings.demo_mode else "llm")


@app.post("/api/triage", response_model=TriageDecision)
async def triage(payload: TriageRequest) -> TriageDecision:
    try:
        return triage_message(payload.message, payload.conversation)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from None
    except (errors.APIError, TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The model could not complete this request. Please try again.",
        ) from None
