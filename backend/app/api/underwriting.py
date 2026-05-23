"""Underwriting run initiation, status, and results retrieval."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Application, MatchRun
from ..schemas.match import MatchRunOut, MatchRunSummary
from ..workflow import run_underwriting

router = APIRouter(prefix="/api", tags=["Underwriting"])


@router.post(
    "/applications/{application_id}/underwrite",
    response_model=MatchRunOut,
    status_code=status.HTTP_201_CREATED,
)
async def underwrite(application_id: int, db: Session = Depends(get_db)):
    """Run the underwriting workflow for an application and return the full result."""
    if db.get(Application, application_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application {application_id} not found",
        )
    return await run_underwriting(db, application_id)


@router.get("/runs/{run_id}", response_model=MatchRunOut)
def get_run(run_id: int, db: Session = Depends(get_db)):
    run = db.get(MatchRun, run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Run {run_id} not found"
        )
    return run


@router.get(
    "/applications/{application_id}/runs", response_model=list[MatchRunSummary]
)
def list_runs(application_id: int, db: Session = Depends(get_db)):
    return (
        db.query(MatchRun)
        .filter(MatchRun.application_id == application_id)
        .order_by(MatchRun.id.desc())
        .all()
    )
