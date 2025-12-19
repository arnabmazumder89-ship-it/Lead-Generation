"""Scraper schemas for API validation."""
from pydantic import BaseModel, HttpUrl
from typing import Optional, Dict, List
from datetime import datetime


class ScraperCreate(BaseModel):
    """Schema for creating a new scraper."""
    name: str
    description: Optional[str] = None
    target_url: str
    scraper_type: str = "css_selector"
    selectors: Dict[str, str]  # {"name": ".person-name", "email": ".contact-email"}
    pagination_enabled: bool = False
    pagination_selector: Optional[str] = None
    max_pages: int = 1
    auto_import: bool = True
    lead_source: str = "web_scraper"
    schedule_enabled: bool = False
    schedule_frequency: Optional[str] = None


class ScraperUpdate(BaseModel):
    """Schema for updating scraper."""
    name: Optional[str] = None
    description: Optional[str] = None
    target_url: Optional[str] = None
    selectors: Optional[Dict[str, str]] = None
    pagination_enabled: Optional[bool] = None
    pagination_selector: Optional[str] = None
    max_pages: Optional[int] = None
    auto_import: Optional[bool] = None
    is_active: Optional[bool] = None
    schedule_enabled: Optional[bool] = None
    schedule_frequency: Optional[str] = None


class ScraperResponse(BaseModel):
    """Schema for scraper response."""
    id: int
    tenant_id: int
    created_by: int
    name: str
    description: Optional[str]
    target_url: str
    scraper_type: str
    is_active: bool
    selectors: Dict[str, str]
    pagination_enabled: bool
    pagination_selector: Optional[str]
    max_pages: int
    auto_import: bool
    lead_source: str
    schedule_enabled: bool
    schedule_frequency: Optional[str]
    last_run: Optional[datetime]
    next_run: Optional[datetime]
    total_runs: int
    total_leads_found: int
    total_leads_imported: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ScraperRunRequest(BaseModel):
    """Schema for executing a scraper."""
    scraper_id: int
    max_pages: Optional[int] = None  # Override default max_pages


class ScraperRunResponse(BaseModel):
    """Schema for scraper run result."""
    id: int
    scraper_id: int
    status: str
    started_at: datetime
    completed_at: Optional[datetime]
    pages_scraped: int
    leads_found: int
    leads_imported: int
    error_message: Optional[str]
    results: Optional[List[Dict]]
    created_at: datetime
    
    class Config:
        from_attributes = True


class ScraperTestRequest(BaseModel):
    """Schema for testing scraper selectors."""
    url: str
    selectors: Dict[str, str]


class ScraperListResponse(BaseModel):
    """Schema for list of scrapers."""
    success: bool
    total: int
    scrapers: List[ScraperResponse]
