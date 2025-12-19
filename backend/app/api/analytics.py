from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List, Dict
from ..database.session import get_db
from ..schemas.analytics import AnalyticsOverview
from ..services.analytics_service import AnalyticsService
from ..core.dependencies import get_current_user
from ..models.user import User


router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview", response_model=AnalyticsOverview)
async def get_analytics_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get analytics overview - matches API contract.
    
    Output: conversion_rate, lead_counts, time_series
    """
    return AnalyticsService.get_overview(db)


@router.get("/conversion-by-source", response_model=List[Dict])
async def get_conversion_by_source(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get conversion rates grouped by lead source.
    
    Output: list of {source, total_leads, converted, conversion_rate}
    """
    return AnalyticsService.get_conversion_rate_by_source(db)


@router.get("/lead-score-distribution", response_model=List[Dict])
async def get_lead_score_distribution(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get distribution of leads by score ranges and their conversion rates.
    
    Output: list of {score_range, count, converted, conversion_rate}
    """
    return AnalyticsService.get_lead_score_distribution(db)


@router.get("/time-to-conversion", response_model=Dict)
async def get_time_to_conversion(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get average time from lead creation to conversion.
    
    Output: {average_days, median_days, total_conversions}
    """
    return AnalyticsService.get_average_time_to_conversion(db)
