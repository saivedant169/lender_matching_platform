"""Aggregated API router."""
from fastapi import APIRouter

from . import applications, lenders, underwriting

api_router = APIRouter()
api_router.include_router(applications.router)
api_router.include_router(lenders.router)
api_router.include_router(underwriting.router)

__all__ = ["api_router"]
