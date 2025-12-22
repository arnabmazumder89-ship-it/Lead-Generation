from pydantic import BaseModel
from typing import Optional, Dict, Any, List


class LeadAnalysisRequest(BaseModel):
    """Request schema for AI lead analysis."""
    lead_id: int


class BulkLeadAnalysisRequest(BaseModel):
    """Request schema for analyzing multiple found leads with AI."""
    lead_ids: Optional[List[int]] = None  # Specific lead IDs to analyze
    import_batch_id: Optional[str] = None  # Or analyze all leads from a batch
    product_description: str  # Your product/service description for context
    target_criteria: Optional[str] = None  # Optional target criteria


class PainPointAnalysisRequest(BaseModel):
    """Request schema for pain point analysis."""
    pain_point_text: str


class EmailGenerationRequest(BaseModel):
    """Request schema for AI email generation."""
    lead_id: int
    context: str = "welcome"  # welcome, follow_up, demo_confirmation


class NextActionRequest(BaseModel):
    """Request schema for next action suggestion."""
    lead_id: int


class LeadSearchRequest(BaseModel):
    """Request schema for AI-powered lead search."""
    query: str


class WebLeadFinderRequest(BaseModel):
    """Request schema for finding new leads on the web."""
    product_description: str
    target_criteria: Optional[str] = None


class ColdEmailCampaignRequest(BaseModel):
    """Request schema for sending cold emails to discovered leads."""
    target_companies: list
    email_subject: str
    email_template: str
    sender_name: str
    telegram_chat_id: str
    admin_email: str


class AIResponse(BaseModel):
    """Generic AI response schema."""
    success: bool
    data: Optional[Dict[str, Any]] = None
    message: Optional[str] = None
    ai_enabled: bool
