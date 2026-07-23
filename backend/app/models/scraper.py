"""Scraper model for web scraping configurations."""
from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime, ForeignKey, Index
from datetime import datetime
from ..core.time_utils import utcnow
from ..database.base import Base
from ..database.types import JSONType


class Scraper(Base):
    """Web scraper configuration model."""
    
    __tablename__ = "scrapers"

    __table_args__ = (
        Index("idx_scrapers_tenant", "tenant_id"),
    )

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Basic info
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    target_url = Column(String, nullable=False)  # URL or URL pattern to scrape
    
    # Scraper configuration
    scraper_type = Column(String, default="css_selector")  # css_selector, xpath, api
    is_active = Column(Boolean, default=True)
    
    # CSS Selectors for data extraction
    selectors = Column(JSONType, nullable=False)  # {"name": ".person-name", "email": ".email", etc.}
    
    # Pagination
    pagination_enabled = Column(Boolean, default=False)
    pagination_selector = Column(String, nullable=True)  # CSS selector for next page button
    max_pages = Column(Integer, default=1)
    
    # Import settings
    auto_import = Column(Boolean, default=True)
    lead_source = Column(String, default="web_scraper")  # Source tag for imported leads
    
    # Scheduling
    schedule_enabled = Column(Boolean, default=False)
    schedule_frequency = Column(String, nullable=True)  # daily, weekly, monthly
    last_run = Column(DateTime(timezone=True), nullable=True)
    next_run = Column(DateTime(timezone=True), nullable=True)
    
    # Results tracking
    total_runs = Column(Integer, default=0)
    total_leads_found = Column(Integer, default=0)
    total_leads_imported = Column(Integer, default=0)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class ScraperRun(Base):
    """Scraper execution history."""
    
    __tablename__ = "scraper_runs"

    __table_args__ = (
        Index("idx_scraper_runs_scraper", "scraper_id"),
    )

    id = Column(Integer, primary_key=True, index=True)
    scraper_id = Column(Integer, ForeignKey("scrapers.id"), nullable=False)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    
    # Run details
    status = Column(String, nullable=False)  # running, completed, failed
    started_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Results
    pages_scraped = Column(Integer, default=0)
    leads_found = Column(Integer, default=0)
    leads_imported = Column(Integer, default=0)
    
    # Error tracking
    error_message = Column(Text, nullable=True)
    
    # Raw results (JSON array of scraped data)
    results = Column(JSONType, nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
