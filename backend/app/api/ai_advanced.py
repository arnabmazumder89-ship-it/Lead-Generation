from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime

from ..database.session import get_db
from ..schemas.ai import AIResponse
from ..models.user import User
from ..models.tenant import Tenant
from ..models.ai_conversation import AIConversation, AIUsageLog, AIConversationType
from ..core.dependencies import get_current_user
from ..core.tenant_context import require_tenant, check_ai_quota, increment_ai_usage
from ..services.advanced_ai_service import get_advanced_ai_service
from ..core.time_utils import utcnow

router = APIRouter(prefix="/ai/advanced", tags=["ai-advanced"])


# ========== Schemas ==========

class LeadEnrichmentRequest(BaseModel):
    """Request to enrich lead data."""
    lead_id: int


class ContentGenerationRequest(BaseModel):
    """Request to generate content."""
    content_type: str  # email, blog_post, social_media, case_study, sales_script
    topic: str
    tone: str = "professional"
    length: str = "medium"  # short, medium, long
    target_audience: str = "business professionals"


class SentimentAnalysisRequest(BaseModel):
    """Request to analyze sentiment."""
    text: str


class EmailSequenceRequest(BaseModel):
    """Request to generate email sequence."""
    lead_id: int
    campaign_goal: str
    num_emails: int = 3


class ObjectionHandlingRequest(BaseModel):
    """Request for objection handling."""
    objection: str
    lead_id: Optional[int] = None


class CompetitiveIntelRequest(BaseModel):
    """Request for competitive intelligence."""
    competitor_name: str
    your_product: str


class BulkLeadScoringRequest(BaseModel):
    """Request to score multiple leads."""
    lead_ids: List[int]


class PlatformSearchRequest(BaseModel):
    """Request to search platforms for leads using AI."""
    query: str  # Natural language query (e.g., "software engineers in San Francisco")
    platforms: List[str] = ["linkedin", "apollo"]  # Platforms to search
    max_results: int = 50  # Max results per platform
    auto_import: bool = True  # Auto-import found leads
    target_criteria: Optional[str] = None  # Optional specific criteria (industry, company size, location, job title, etc.)


class ConversationAnalysisRequest(BaseModel):
    """Request to analyze conversation."""
    conversation_id: int


# ========== Helper Functions ==========

def log_ai_usage(
    db: Session,
    tenant: Tenant,
    user: User,
    endpoint: str,
    conversation_type: AIConversationType,
    conversation_id: Optional[int] = None,
    request_data: Dict = None,
    response_summary: str = None,
    success: bool = True,
    tokens_used: int = 1
):
    """Log AI usage for analytics and billing."""
    usage_log = AIUsageLog(
        tenant_id=tenant.id,
        user_id=user.id,
        endpoint=endpoint,
        conversation_type=conversation_type,
        conversation_id=conversation_id,
        tokens_used=tokens_used,
        request_data=request_data or {},
        response_summary=response_summary,
        success=success
    )
    db.add(usage_log)
    
    # Increment tenant usage
    increment_ai_usage(db, tenant, tokens_used)
    
    db.commit()


# ========== Endpoints ==========

@router.post("/enrich-lead", response_model=AIResponse)
async def enrich_lead(
    request: LeadEnrichmentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant: Tenant = Depends(check_ai_quota())
):
    """
    Enrich lead with AI-powered business intelligence.
    Finds company info, decision maker profile, engagement strategy, etc.
    """
    # Get lead (with tenant isolation)
    from ..models.lead import Lead
    lead = db.query(Lead).filter(
        Lead.id == request.lead_id,
        Lead.tenant_id == tenant.id
    ).first()
    
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    # Prepare lead data
    lead_data = {
        "name": lead.name,
        "email": lead.email,
        "phone": lead.phone,
        "company": getattr(lead, "company", "Unknown"),
        "industry": getattr(lead, "industry", "Unknown"),
        "company_size": lead.company_size
    }
    
    # Get AI service
    ai_service = get_advanced_ai_service()
    enrichment = ai_service.enrich_lead(lead_data)
    
    if enrichment:
        # Log usage
        log_ai_usage(
            db, tenant, current_user,
            endpoint="/ai/advanced/enrich-lead",
            conversation_type=AIConversationType.LEAD_ENRICHMENT,
            request_data={"lead_id": request.lead_id},
            response_summary="Lead enriched successfully",
            tokens_used=1
        )
        
        return AIResponse(
            success=True,
            data=enrichment,
            ai_enabled=True
        )
    
    return AIResponse(
        success=False,
        message="Failed to enrich lead",
        ai_enabled=True
    )


@router.post("/generate-content", response_model=AIResponse)
async def generate_content(
    request: ContentGenerationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant: Tenant = Depends(check_ai_quota())
):
    """
    Generate marketing/sales content using AI.
    Types: email, blog_post, social_media, case_study, sales_script
    """
    ai_service = get_advanced_ai_service()
    content = ai_service.generate_content(
        content_type=request.content_type,
        topic=request.topic,
        tone=request.tone,
        length=request.length,
        target_audience=request.target_audience
    )
    
    if content:
        # Create conversation record
        conversation = AIConversation(
            tenant_id=tenant.id,
            user_id=current_user.id,
            conversation_type=AIConversationType.CONTENT_GENERATION,
            title=f"{request.content_type}: {request.topic[:50]}",
            messages=[
                {
                    "role": "user",
                    "content": f"Generate {request.content_type} about {request.topic}",
                    "timestamp": utcnow().isoformat()
                },
                {
                    "role": "assistant",
                    "content": content[:500],  # Store preview
                    "timestamp": utcnow().isoformat()
                }
            ]
        )
        db.add(conversation)
        db.flush()
        
        # Log usage
        log_ai_usage(
            db, tenant, current_user,
            endpoint="/ai/advanced/generate-content",
            conversation_type=AIConversationType.CONTENT_GENERATION,
            conversation_id=conversation.id,
            request_data=request.dict(),
            response_summary=f"Generated {request.content_type}",
            tokens_used=2  # Content generation uses more tokens
        )
        
        return AIResponse(
            success=True,
            data={
                "content": content,
                "content_type": request.content_type,
                "conversation_id": conversation.id
            },
            ai_enabled=True
        )
    
    return AIResponse(
        success=False,
        message="Failed to generate content",
        ai_enabled=True
    )


@router.post("/analyze-sentiment", response_model=AIResponse)
async def analyze_sentiment(
    request: SentimentAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant: Tenant = Depends(check_ai_quota())
):
    """
    Analyze sentiment of text (email, message, feedback).
    Returns sentiment score, emotions, urgency level, suggested response.
    """
    ai_service = get_advanced_ai_service()
    analysis = ai_service.analyze_sentiment(request.text)
    
    if analysis:
        # Log usage
        log_ai_usage(
            db, tenant, current_user,
            endpoint="/ai/advanced/analyze-sentiment",
            conversation_type=AIConversationType.SENTIMENT_ANALYSIS,
            request_data={"text_length": len(request.text)},
            response_summary=f"Sentiment: {analysis.get('sentiment', 'unknown')}",
            tokens_used=1
        )
        
        return AIResponse(
            success=True,
            data=analysis,
            ai_enabled=True
        )
    
    return AIResponse(
        success=False,
        message="Failed to analyze sentiment",
        ai_enabled=True
    )


@router.post("/generate-email-sequence", response_model=AIResponse)
async def generate_email_sequence(
    request: EmailSequenceRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant: Tenant = Depends(check_ai_quota())
):
    """
    Generate a complete email drip campaign sequence.
    """
    # Get lead
    from ..models.lead import Lead
    lead = db.query(Lead).filter(
        Lead.id == request.lead_id,
        Lead.tenant_id == tenant.id
    ).first()
    
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    lead_data = {
        "name": lead.name,
        "industry": getattr(lead, "industry", "Unknown"),
        "company_size": lead.company_size,
        "pain_point": getattr(lead, "pain_point", "business improvement")
    }
    
    ai_service = get_advanced_ai_service()
    sequence = ai_service.generate_email_sequence(
        lead_data=lead_data,
        campaign_goal=request.campaign_goal,
        num_emails=request.num_emails
    )
    
    if sequence:
        # Log usage
        log_ai_usage(
            db, tenant, current_user,
            endpoint="/ai/advanced/generate-email-sequence",
            conversation_type=AIConversationType.EMAIL_GENERATION,
            request_data=request.dict(),
            response_summary=f"Generated {len(sequence)} email sequence",
            tokens_used=request.num_emails  # More emails = more tokens
        )
        
        return AIResponse(
            success=True,
            data={
                "sequence": sequence,
                "total_emails": len(sequence),
                "campaign_goal": request.campaign_goal
            },
            ai_enabled=True
        )
    
    return AIResponse(
        success=False,
        message="Failed to generate email sequence",
        ai_enabled=True
    )


@router.post("/handle-objection", response_model=AIResponse)
async def handle_objection(
    request: ObjectionHandlingRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant: Tenant = Depends(check_ai_quota())
):
    """
    Generate strategies to handle sales objections.
    """
    lead_context = {}
    
    if request.lead_id:
        from ..models.lead import Lead
        lead = db.query(Lead).filter(
            Lead.id == request.lead_id,
            Lead.tenant_id == tenant.id
        ).first()
        
        if lead:
            lead_context = {
                "industry": getattr(lead, "industry", "Unknown"),
                "company_size": lead.company_size,
                "stage": lead.status.value
            }
    
    ai_service = get_advanced_ai_service()
    handling = ai_service.generate_objection_handling(
        objection=request.objection,
        lead_context=lead_context
    )
    
    if handling:
        # Log usage
        log_ai_usage(
            db, tenant, current_user,
            endpoint="/ai/advanced/handle-objection",
            conversation_type=AIConversationType.CONTENT_GENERATION,
            request_data={"objection": request.objection},
            response_summary=f"Objection type: {handling.get('objection_type', 'unknown')}",
            tokens_used=1
        )
        
        return AIResponse(
            success=True,
            data=handling,
            ai_enabled=True
        )
    
    return AIResponse(
        success=False,
        message="Failed to generate objection handling",
        ai_enabled=True
    )


@router.post("/competitive-intel", response_model=AIResponse)
async def competitive_intelligence(
    request: CompetitiveIntelRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant: Tenant = Depends(check_ai_quota())
):
    """
    Generate competitive intelligence and battle cards.
    """
    ai_service = get_advanced_ai_service()
    intel = ai_service.competitive_intelligence(
        competitor_name=request.competitor_name,
        your_product=request.your_product
    )
    
    if intel:
        # Log usage
        log_ai_usage(
            db, tenant, current_user,
            endpoint="/ai/advanced/competitive-intel",
            conversation_type=AIConversationType.CONTENT_GENERATION,
            request_data=request.dict(),
            response_summary=f"Battle card for {request.competitor_name}",
            tokens_used=2
        )
        
        return AIResponse(
            success=True,
            data=intel,
            ai_enabled=True
        )
    
    return AIResponse(
        success=False,
        message="Failed to generate competitive intelligence",
        ai_enabled=True
    )


@router.post("/bulk-score-leads", response_model=AIResponse)
async def bulk_score_leads(
    request: BulkLeadScoringRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant: Tenant = Depends(check_ai_quota())
):
    """
    Score and prioritize multiple leads at once.
    """
    # Get leads (with tenant isolation)
    from ..models.lead import Lead
    leads = db.query(Lead).filter(
        Lead.id.in_(request.lead_ids),
        Lead.tenant_id == tenant.id
    ).all()
    
    if not leads:
        raise HTTPException(status_code=404, detail="No leads found")
    
    leads_data = [
        {
            "name": lead.name,
            "company": getattr(lead, "company", "Unknown"),
            "industry": getattr(lead, "industry", "Unknown"),
            "company_size": lead.company_size
        }
        for lead in leads
    ]
    
    ai_service = get_advanced_ai_service()
    scoring = ai_service.bulk_lead_scoring(leads_data)
    
    if scoring:
        # Log usage
        log_ai_usage(
            db, tenant, current_user,
            endpoint="/ai/advanced/bulk-score-leads",
            conversation_type=AIConversationType.LEAD_ANALYSIS,
            request_data={"lead_count": len(leads)},
            response_summary=f"Scored {len(leads)} leads",
            tokens_used=len(leads) // 5 + 1  # Batch scoring is more efficient
        )
        
        return AIResponse(
            success=True,
            data={
                "lead_scores": scoring,
                "total_scored": len(scoring)
            },
            ai_enabled=True
        )
    
    return AIResponse(
        success=False,
        message="Failed to score leads",
        ai_enabled=True
    )


@router.post("/search-platforms", response_model=AIResponse)
async def ai_search_platforms(
    request: PlatformSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant: Tenant = Depends(require_tenant()),
    check_quota: bool = Depends(check_ai_quota)
):
    """
    Use AI to search multiple platforms (LinkedIn, Apollo, etc.) for leads.
    
    The AI will:
    1. Parse the natural language query
    2. Search configured platforms
    3. Return and optionally import leads
    
    Example queries:
    - "Find 50 CTOs at SaaS companies in San Francisco"
    - "Search LinkedIn for software engineers"
    - "Get leads for marketing managers at Series A startups"
    """
    advanced_ai = get_advanced_ai_service()
    
    if not advanced_ai.ai.enabled:
        return AIResponse(
            success=False,
            message="AI service not configured",
            ai_enabled=False
        )
    
    # Search platforms using AI
    search_results = advanced_ai.search_leads_on_platforms(
        query=request.query,
        platforms=request.platforms,
        max_results=request.max_results,
        auto_import=request.auto_import,
        target_criteria=request.target_criteria
    )
    
    if not search_results:
        log_ai_usage(
            db, tenant, current_user,
            endpoint="/ai/advanced/search-platforms",
            conversation_type=AIConversationType.LEAD_SEARCH,
            request_data={"query": request.query, "platforms": request.platforms},
            success=False,
            tokens_used=1
        )
        
        return AIResponse(
            success=False,
            message="Platform search failed",
            ai_enabled=True
        )
    
    # Import leads if auto_import is enabled
    imported_count = 0
    batch_id = None
    
    if request.auto_import and search_results["total_found"] > 0:
        from ..schemas.lead import LeadCreate, BulkLeadCreate
        from ..services.lead_service import LeadService
        import uuid
        
        batch_id = str(uuid.uuid4())
        all_leads = []
        
        for platform, platform_leads in search_results["leads_by_platform"].items():
            for lead_data in platform_leads:
                try:
                    all_leads.append(LeadCreate(**lead_data))
                except Exception as e:
                    print(f"Error creating lead: {e}")
        
        if all_leads:
            try:
                bulk_data = BulkLeadCreate(
                    leads=all_leads,
                    skip_duplicates=True,
                    import_batch_id=batch_id
                )
                
                import_result = LeadService.bulk_import_leads(db, bulk_data, tenant.id)
                imported_count = import_result.imported
            except Exception as e:
                print(f"Error importing leads: {e}")
    
    # Log usage
    log_ai_usage(
        db, tenant, current_user,
        endpoint="/ai/advanced/search-platforms",
        conversation_type=AIConversationType.LEAD_SEARCH,
        request_data={
            "query": request.query,
            "platforms": request.platforms,
            "max_results": request.max_results
        },
        response_summary=f"Found {search_results['total_found']} leads, imported {imported_count}",
        success=True,
        tokens_used=2
    )
    
    return AIResponse(
        success=True,
        message=f"Searched {len(search_results['searched_platforms'])} platforms and found {search_results['total_found']} leads. Imported {imported_count} new leads.",
        data={
            "query": request.query,
            "platforms_searched": search_results["searched_platforms"],
            "total_found": search_results["total_found"],
            "leads_by_platform": {
                platform: len(leads) 
                for platform, leads in search_results["leads_by_platform"].items()
            },
            "imported_count": imported_count,
            "batch_id": batch_id,
            "errors": search_results.get("errors", [])
        },
        ai_enabled=True
    )


@router.get("/conversations", response_model=AIResponse)
async def list_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant: Tenant = Depends(require_tenant()),
    limit: int = 50,
    conversation_type: Optional[AIConversationType] = None
):
    """
    List AI conversations for current tenant.
    """
    query = db.query(AIConversation).filter(
        AIConversation.tenant_id == tenant.id,
        AIConversation.is_active == True
    )
    
    if conversation_type:
        query = query.filter(AIConversation.conversation_type == conversation_type)
    
    conversations = query.order_by(
        AIConversation.last_message_at.desc()
    ).limit(limit).all()
    
    return AIResponse(
        success=True,
        data={
            "conversations": [
                {
                    "id": conv.id,
                    "type": conv.conversation_type.value,
                    "title": conv.title,
                    "message_count": len(conv.messages) if conv.messages else 0,
                    "created_at": conv.created_at.isoformat(),
                    "last_message_at": conv.last_message_at.isoformat(),
                    "is_starred": conv.is_starred
                }
                for conv in conversations
            ],
            "total": len(conversations)
        },
        ai_enabled=True
    )


@router.get("/usage-stats", response_model=AIResponse)
async def get_ai_usage_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant: Tenant = Depends(require_tenant())
):
    """
    Get AI usage statistics for current tenant.
    """
    # Get usage logs
    total_requests = db.query(AIUsageLog).filter(
        AIUsageLog.tenant_id == tenant.id
    ).count()
    
    # Usage by type
    from sqlalchemy import func
    usage_by_type = db.query(
        AIUsageLog.conversation_type,
        func.count(AIUsageLog.id).label("count")
    ).filter(
        AIUsageLog.tenant_id == tenant.id
    ).group_by(AIUsageLog.conversation_type).all()
    
    return AIResponse(
        success=True,
        data={
            "current_period": {
                "used": tenant.ai_requests_used,
                "limit": tenant.ai_requests_limit,
                "remaining": tenant.ai_requests_remaining,
                "percentage_used": (tenant.ai_requests_used / tenant.ai_requests_limit * 100) if tenant.ai_requests_limit > 0 else 0
            },
            "total_requests_all_time": total_requests,
            "usage_by_type": [
                {
                    "type": usage[0].value if usage[0] else "unknown",
                    "count": usage[1]
                }
                for usage in usage_by_type
            ],
            "plan": tenant.subscription_plan.value
        },
        ai_enabled=True
    )
