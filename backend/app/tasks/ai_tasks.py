"""Background tasks for AI operations."""
from typing import Dict, List
from ..core.celery_app import celery_app
from ..services.azure_openai_service import AzureOpenAIService
from ..services.gemini_service import GeminiService
from ..core.cache import cache


@celery_app.task(name="app.tasks.ai.process_ai_query")
def process_ai_query_task(
    query: str,
    provider: str = "azure",
    context: Dict = None
) -> Dict:
    """
    Background task for AI query processing.
    
    Args:
        query: User query
        provider: AI provider (azure or gemini)
        context: Additional context
    
    Returns:
        AI response
    """
    try:
        if provider == "azure":
            service = AzureOpenAIService()
            response = service.generate_response(query, context)
        else:
            service = GeminiService()
            response = service.generate_response(query, context)
        
        return {
            "success": True,
            "response": response
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@celery_app.task(name="app.tasks.ai.batch_lead_enrichment")
def batch_lead_enrichment_task(lead_ids: List[int], tenant_id: int) -> Dict:
    """
    Background task to enrich multiple leads with AI.
    
    Args:
        lead_ids: List of lead IDs to enrich
        tenant_id: Tenant ID
    
    Returns:
        Enrichment results
    """
    from ..database.session import SessionLocal
    from ..models.lead import Lead
    
    db = SessionLocal()
    try:
        enriched = 0
        failed = 0
        
        for lead_id in lead_ids:
            try:
                lead = db.query(Lead).filter(
                    Lead.id == lead_id,
                    Lead.tenant_id == tenant_id
                ).first()
                
                if lead:
                    # AI enrichment logic here
                    # This is a placeholder - implement actual enrichment
                    enriched += 1
            except Exception:
                failed += 1
        
        return {
            "success": True,
            "enriched": enriched,
            "failed": failed
        }
    finally:
        db.close()
