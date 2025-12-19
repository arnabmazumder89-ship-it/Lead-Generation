from pydantic import BaseModel
from typing import Dict, List, Any


class AnalyticsOverview(BaseModel):
    """Schema for analytics overview - matches API contract."""
    conversion_rate: float
    lead_counts: Dict[str, int]
    time_series: List[Dict[str, Any]]
