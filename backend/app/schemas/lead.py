from pydantic import BaseModel, EmailStr, field_validator
from datetime import datetime
from typing import Optional, Dict, Any, List
from ..models.lead import LeadStatus


class LeadBase(BaseModel):
    """Base lead schema."""
    name: str
    email: EmailStr
    phone: str
    source: str  # apollo, linkedin, upwork, freelancer, fiverr, remoteok, weworkremotely, wellfound, ycombinator, stackoverflow, indeed, ai_search, website, etc.
    company_size: Optional[int] = None
    source_id: Optional[str] = None  # External platform ID
    import_batch_id: Optional[str] = None
    extra_data: Optional[Dict[str, Any]] = None
    
    @field_validator('source_id', mode='before')
    @classmethod
    def coerce_source_id(cls, v):
        """Accept a numeric external id.

        Several platforms hand back integer ids — dev.to returns
        `user_id: 802311` — and pydantic v2 will not silently coerce int to
        str, so every one of those leads was rejected and dropped on import.
        """
        if v is None or isinstance(v, str):
            return v
        return str(v)

    @field_validator('source')
    @classmethod
    def validate_source(cls, v: str) -> str:
        """Validate and normalize source."""
        valid_sources = [
            # B2B Prospecting
            'apollo', 'linkedin',
            # Freelance Marketplaces
            'upwork', 'freelancer', 'fiverr', 'peopleperhour', 'toptal', 'contra', 'gun.io',
            # Remote Job Boards
            'remoteok', 'weworkremotely', 'remote.co',
            # Startup Job Boards
            'wellfound', 'angellist', 'ycombinator',
            # Tech Job Boards
            'stackoverflow', 'hackerrank',
            # General Job Boards
            'indeed', 'glassdoor', 'linkedin_jobs',
            # Niche Platforms
            'zapier_experts', 'n8n_community', 'dribbble', 'behance',
            # Consulting/Agency
            'clutch', 'goodfirms', 'designrush',
            # Internal Sources
            'ai_search', 'website', 'referral', 'manual', 'csv_import'
        ]
        
        source_lower = v.lower().replace(' ', '_').replace('.', '')
        
        # Allow any source, but warn if not in standard list
        if source_lower not in valid_sources:
            # Still allow it, but could log a warning
            pass
        
        return source_lower


class LeadCreate(LeadBase):
    """Schema for creating a lead - matches API contract."""
    pass


class LeadUpdate(BaseModel):
    """Schema for updating a lead - matches API contract."""
    status: Optional[LeadStatus] = None
    assigned_to: Optional[int] = None
    notes: Optional[str] = None  # Notes are handled via Activity


class LeadResponse(LeadBase):
    """Schema for lead response."""
    id: int
    status: LeadStatus
    lead_score: int
    score_breakdown: Optional[Dict[str, Any]] = None  # fit/intent/reachability + reasons
    assigned_to: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


class LeadListResponse(BaseModel):
    """Schema for list of leads - matches API contract."""
    leads: list[LeadResponse]
    total: int


class BulkLeadCreate(BaseModel):
    """Schema for bulk lead import."""
    leads: List[LeadCreate]
    import_batch_id: Optional[str] = None
    skip_duplicates: bool = True


class LeadImportResult(BaseModel):
    """Result of lead import operation."""
    total: int
    imported: int
    skipped: int
    errors: List[str] = []
    import_batch_id: Optional[str] = None


class LeadImportStatus(BaseModel):
    """Status of an import batch."""
    import_batch_id: str
    total_leads: int
    source: str
    imported_at: datetime
    tenant_id: int
