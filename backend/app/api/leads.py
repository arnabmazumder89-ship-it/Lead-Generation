from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from ..database.session import get_db
from ..schemas.lead import (
    LeadCreate, 
    LeadUpdate, 
    LeadResponse, 
    LeadListResponse,
    BulkLeadCreate,
    LeadImportResult,
    LeadImportStatus
)
from ..services.lead_service import LeadService
from ..integrations.n8n_webhook import N8nWebhook
from ..core.dependencies import get_current_user, get_current_tenant
from ..models.user import User


router = APIRouter(prefix="/leads", tags=["leads"])


@router.post("", response_model=LeadResponse, status_code=status.HTTP_201_CREATED)
async def create_lead(
    lead_data: LeadCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Create a new lead - matches API contract.
    
    Input: name, email, phone, source, company_size
    Side effect: trigger_n8n_event (and high_intent_lead if score >= 60)
    """
    # Create lead with automatic scoring
    lead = LeadService.create_lead(db, lead_data, tenant_id)
    
    # Trigger n8n webhook in background - matches automation_events specification
    background_tasks.add_task(
        N8nWebhook.lead_created,
        lead_id=lead.id,
        name=lead.name,
        email=lead.email,
        phone=lead.phone,
        source=lead.source,
        lead_score=lead.lead_score
    )
    
    # Trigger high-intent lead workflow if score >= 60
    if lead.lead_score >= 60:
        background_tasks.add_task(
            N8nWebhook.high_intent_lead,
            lead_id=lead.id,
            name=lead.name,
            email=lead.email,
            lead_score=lead.lead_score,
            source=lead.source
        )
    
    return lead


@router.get("", response_model=LeadListResponse)
async def get_leads(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Get all leads - matches API contract.
    
    Output: list_of_leads
    """
    leads, total = LeadService.get_leads(db, tenant_id, skip, limit)
    return LeadListResponse(leads=leads, total=total)


@router.get("/{lead_id}", response_model=LeadResponse)
async def get_lead(
    lead_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """Get a single lead by ID."""
    lead = LeadService.get_lead_by_id(db, lead_id, tenant_id)
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found"
        )
    return lead


@router.put("/{lead_id}", response_model=LeadResponse)
async def update_lead(
    lead_id: int,
    lead_data: LeadUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Update a lead - matches API contract.
    
    Input: status, assigned_to, notes
    """
    lead = LeadService.update_lead(db, lead_id, lead_data, current_user.id, tenant_id)
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found"
        )
    return lead


@router.delete("/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_lead(
    lead_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """Delete a lead."""
    success = LeadService.delete_lead(db, lead_id, tenant_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found"
        )


@router.post("/import/bulk", response_model=LeadImportResult)
async def bulk_import_leads(
    bulk_data: BulkLeadCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Import leads in bulk from Apollo, LinkedIn, Upwork, or other sources.
    
    Features:
    - Automatic deduplication by email and source_id
    - Batch tracking for grouping imports
    - Support for source-specific metadata
    - Automatic lead scoring
    
    Sources supported: apollo, linkedin, upwork, csv, website
    """
    result = LeadService.bulk_import_leads(db, bulk_data, tenant_id or 1)  # Default to tenant 1 if None
    
    # Trigger webhooks for successfully imported leads
    if result.imported > 0 and result.import_batch_id:
        background_tasks.add_task(
            N8nWebhook.trigger_event,
            event="bulk_import_completed",
            data={
                "batch_id": result.import_batch_id,
                "total": result.total,
                "imported": result.imported,
                "skipped": result.skipped,
                "tenant_id": tenant_id
            }
        )
    
    return result


@router.get("/import/status", response_model=List[LeadImportStatus])
async def get_import_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Get all import batches and their status for the current tenant.
    
    Returns a list of import batches with:
    - Batch ID
    - Source platform
    - Total leads imported
    - Import timestamp
    """
    batches = LeadService.get_import_batches(db, tenant_id or 1)  # Default to tenant 1 if None
    return batches
