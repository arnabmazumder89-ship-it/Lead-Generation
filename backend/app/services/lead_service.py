from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid
from ..models.lead import Lead, LeadStatus
from ..models.activity import Activity, ActivityType
from ..schemas.lead import LeadCreate, LeadUpdate, BulkLeadCreate, LeadImportResult


class LeadService:
    """Service for lead operations."""
    
    @staticmethod
    def calculate_lead_score(source: str, company_size: Optional[int] = None) -> int:
        """
        Calculate lead score based on source and company size.
        
        Lead scoring rules:
        - High-value sources (apollo, linkedin, upwork, ai_search): +40 points
        - automation_audit or crm_audit source: +30 points
        - Company size > 10: +20 points
        - Company size > 50: +30 points
        """
        score = 0
        
        # Source-based scoring
        source_lower = source.lower()
        if source_lower in ["apollo", "linkedin", "upwork", "ai_search"]:
            score += 40  # Third-party lead databases and AI-discovered leads are high intent
        elif source in ["sales_followups_landing", "automation_audit"]:
            score += 30
        elif source in ["crm_cleanup_landing", "crm_audit"]:
            score += 30
        elif source in ["social_media", "email_campaign"]:
            score += 15
        elif source == "referral":
            score += 25
        elif source == "website":
            score += 10
        
        # Company size scoring
        if company_size:
            if company_size > 50:
                score += 30
            elif company_size > 10:
                score += 20
            elif company_size > 5:
                score += 10
        
        return score
    
    @staticmethod
    def create_lead(db: Session, lead_data: LeadCreate, tenant_id: Optional[int] = None) -> Lead:
        """Create a new lead with automatic lead scoring."""
        # Calculate lead score
        lead_score = LeadService.calculate_lead_score(
            lead_data.source,
            lead_data.company_size
        )
        
        lead = Lead(
            tenant_id=tenant_id,
            name=lead_data.name,
            email=lead_data.email,
            phone=lead_data.phone,
            source=lead_data.source,
            company_size=lead_data.company_size,
            status=LeadStatus.NEW,
            lead_score=lead_score,
            source_id=lead_data.source_id,
            import_batch_id=lead_data.import_batch_id,
            extra_data=lead_data.extra_data
        )
        db.add(lead)
        db.commit()
        db.refresh(lead)
        return lead
    
    @staticmethod
    def get_leads(db: Session, tenant_id: Optional[int] = None, skip: int = 0, limit: int = 100) -> tuple[List[Lead], int]:
        """Get all leads with pagination and optional tenant filtering."""
        query = db.query(Lead)
        if tenant_id:
            query = query.filter(Lead.tenant_id == tenant_id)
        total = query.count()
        leads = query.offset(skip).limit(limit).all()
        return leads, total
    
    @staticmethod
    def _scoped(db: Session, lead_id: int, tenant_id: Optional[int]):
        """A single lead, constrained to the caller's tenant.

        Callers treat a foreign lead as missing rather than forbidden, so an ID
        from another tenant can't be confirmed to exist by probing.
        """
        query = db.query(Lead).filter(Lead.id == lead_id)
        if tenant_id is not None:
            query = query.filter(Lead.tenant_id == tenant_id)
        return query.first()

    @staticmethod
    def get_lead_by_id(db: Session, lead_id: int, tenant_id: Optional[int] = None) -> Optional[Lead]:
        """Get a lead by ID within the caller's tenant."""
        return LeadService._scoped(db, lead_id, tenant_id)

    @staticmethod
    def get_all_leads(db: Session, tenant_id: Optional[int] = None) -> List[Lead]:
        """Return all leads for optional tenant scope without pagination."""
        query = db.query(Lead)
        if tenant_id:
            query = query.filter(Lead.tenant_id == tenant_id)
        return query.all()
    
    @staticmethod
    def update_lead(db: Session, lead_id: int, lead_data: LeadUpdate, user_id: int,
                    tenant_id: Optional[int] = None) -> Optional[Lead]:
        """Update a lead and log activity."""
        lead = LeadService._scoped(db, lead_id, tenant_id)
        if not lead:
            return None
        
        # Track changes for activity log. The type reflects the most specific
        # thing that happened, so the timeline can render the right icon.
        changes = []
        activity_type = ActivityType.NOTE

        if lead_data.status is not None and lead.status != lead_data.status:
            old_status = lead.status.value if lead.status else None
            new_status = getattr(lead_data.status, "value", lead_data.status)
            changes.append(f"Status changed from {old_status} to {new_status}")
            lead.status = lead_data.status
            activity_type = ActivityType.STATUS_CHANGE

        if lead_data.assigned_to is not None and lead.assigned_to != lead_data.assigned_to:
            changes.append(f"Assigned to user {lead_data.assigned_to}")
            lead.assigned_to = lead_data.assigned_to
            activity_type = ActivityType.ASSIGNMENT

        if lead_data.notes:
            changes.append(f"Note: {lead_data.notes}")

        # Log activity
        if changes:
            activity = Activity(
                lead_id=lead_id,
                user_id=user_id,
                activity_type=activity_type,
                content="; ".join(changes),
            )
            db.add(activity)

        db.commit()
        db.refresh(lead)
        return lead
    
    @staticmethod
    def delete_lead(db: Session, lead_id: int, tenant_id: Optional[int] = None) -> bool:
        """Delete a lead within the caller's tenant."""
        lead = LeadService._scoped(db, lead_id, tenant_id)
        if not lead:
            return False
        db.delete(lead)
        db.commit()
        return True
    
    @staticmethod
    def check_duplicate(db: Session, email: str, source_id: Optional[str], tenant_id: int) -> Optional[Lead]:
        """Check if a lead already exists by email or source_id within a tenant."""
        query = db.query(Lead).filter(Lead.tenant_id == tenant_id)
        
        # Check by email or source_id in a single query
        if source_id:
            return query.filter(
                (Lead.email == email) | (Lead.source_id == source_id)
            ).first()
        else:
            return query.filter(Lead.email == email).first()
    
    @staticmethod
    def bulk_import_leads(
        db: Session, 
        bulk_data: BulkLeadCreate, 
        tenant_id: int
    ) -> LeadImportResult:
        """
        Import leads in bulk with deduplication.
        
        Args:
            db: Database session
            bulk_data: Bulk lead creation data
            tenant_id: Tenant ID for multi-tenant isolation
        
        Returns:
            LeadImportResult with counts and errors
        """
        # Generate batch ID if not provided
        batch_id = bulk_data.import_batch_id or str(uuid.uuid4())
        
        imported = 0
        skipped = 0
        errors = []
        
        for idx, lead_data in enumerate(bulk_data.leads):
            try:
                # Check for duplicates
                existing = LeadService.check_duplicate(
                    db, 
                    lead_data.email, 
                    lead_data.source_id,
                    tenant_id
                )
                
                if existing:
                    if bulk_data.skip_duplicates:
                        skipped += 1
                        continue
                    else:
                        errors.append(f"Lead {idx + 1}: Duplicate email {lead_data.email}")
                        skipped += 1
                        continue
                
                # Set batch ID for tracking
                lead_data.import_batch_id = batch_id
                
                # Create lead
                LeadService.create_lead(db, lead_data, tenant_id)
                imported += 1
                
            except Exception as e:
                errors.append(f"Lead {idx + 1}: {str(e)}")
                skipped += 1
        
        return LeadImportResult(
            total=len(bulk_data.leads),
            imported=imported,
            skipped=skipped,
            errors=errors,
            import_batch_id=batch_id
        )
    
    @staticmethod
    def get_import_batches(db: Session, tenant_id: int) -> List[Dict[str, Any]]:
        """Get all import batches for a tenant."""
        from sqlalchemy import func
        
        batches = db.query(
            Lead.import_batch_id,
            Lead.source,
            func.count(Lead.id).label('total_leads'),
            func.min(Lead.created_at).label('imported_at')
        ).filter(
            Lead.tenant_id == tenant_id,
            Lead.import_batch_id.isnot(None)
        ).group_by(
            Lead.import_batch_id,
            Lead.source
        ).all()
        
        return [
            {
                "import_batch_id": batch.import_batch_id,
                "source": batch.source,
                "total_leads": batch.total_leads,
                "imported_at": batch.imported_at,
                "tenant_id": tenant_id
            }
            for batch in batches
        ]
