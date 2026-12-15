from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid
from ..models.lead import Lead, LeadStatus
from ..models.activity import Activity, ActivityType
from ..schemas.lead import LeadCreate, LeadUpdate, BulkLeadCreate, LeadImportResult
from .lead_scoring import score_lead


class LeadService:
    """Service for lead operations."""
    
    # Intent signal from where the lead came from (max 50).
    SOURCE_SCORES = {
        # Third-party databases and AI discovery: researched, high intent.
        "apollo": 50,
        "linkedin": 50,
        "upwork": 50,
        "ai_search": 50,
        # Asked for an audit — a stated problem.
        "automation_audit": 40,
        "crm_audit": 40,
        "sales_followups_landing": 40,
        "crm_cleanup_landing": 40,
        # Warm introduction.
        "referral": 35,
        # Inbound, unqualified.
        "social_media": 25,
        "email_campaign": 25,
        "website": 20,
        "demo_booking": 40,
        # Scraped leads are researched but unqualified — better than an
        # unknown source, well below a warm referral.
        "web_scraper": 20,
    }

    # Deal size proxy (max 50).
    SIZE_SCORES = [
        (500, 50),
        (200, 40),
        (50, 30),
        (10, 20),
        (5, 10),
    ]

    @staticmethod
    def calculate_lead_score(source: str, company_size: Optional[int] = None) -> int:
        """
        DEPRECATED — superseded by lead_scoring.score_lead().

        This two-factor (source + size) score is no longer used to create or
        rank leads: create_lead(), the bulk import path, and the find-web-leads
        webhook all go through the transparent fit/intent/reachability rubric in
        lead_scoring.py, and the b7c3f1a2d4e5 migration rescored every existing
        row with it. Kept only so nothing that still imports this name breaks;
        do not call it for new work — it will disagree with the stored score.

        Score a lead 0-100 from where it came from and how big the company is.

        The two halves are worth 50 each, so the scale actually reaches 100.
        That matters: the UI renders the score out of 100 and tiers it
        A (>=80) / B (>=60) / C below. The previous weights capped at 70, which
        made tier A unreachable for every lead the system could ever create.
        """
        source_score = LeadService.SOURCE_SCORES.get(source.lower(), 10)

        size_score = 0
        if company_size:
            for threshold, points in LeadService.SIZE_SCORES:
                if company_size > threshold:
                    size_score = points
                    break

        return min(100, source_score + size_score)
    
    @staticmethod
    def score_payload(lead_data: LeadCreate) -> Dict[str, Any]:
        """Flatten a LeadCreate into the dict the rubric scorer reads."""
        return {
            "name": lead_data.name,
            "email": lead_data.email,
            "phone": lead_data.phone,
            "source": lead_data.source,
            "company_size": lead_data.company_size,
            "extra_data": lead_data.extra_data or {},
        }

    @staticmethod
    def create_lead(db: Session, lead_data: LeadCreate, tenant_id: Optional[int] = None) -> Lead:
        """Create a new lead with automatic, explainable lead scoring."""
        # Transparent rubric: overall score plus the attributed breakdown that
        # backs it, so the UI can show *why* a lead scored the way it did.
        breakdown = score_lead(LeadService.score_payload(lead_data))

        lead = Lead(
            tenant_id=tenant_id,
            name=lead_data.name,
            email=lead_data.email,
            phone=lead_data.phone,
            source=lead_data.source,
            company_size=lead_data.company_size,
            status=LeadStatus.NEW,
            lead_score=breakdown.overall,
            score_breakdown=breakdown.as_dict(),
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
        query = LeadService._tenant_filter(db.query(Lead), tenant_id)
        total = query.count()
        leads = query.offset(skip).limit(limit).all()
        return leads, total
    
    @staticmethod
    def _tenant_filter(query, tenant_id: Optional[int]):
        """Fail closed: a user with no tenant sees only tenant-less leads, not everyone's."""
        if tenant_id is None:
            return query.filter(Lead.tenant_id.is_(None))
        return query.filter(Lead.tenant_id == tenant_id)

    @staticmethod
    def _scoped(db: Session, lead_id: int, tenant_id: Optional[int]):
        """A single lead, constrained to the caller's tenant.

        Callers treat a foreign lead as missing rather than forbidden, so an ID
        from another tenant can't be confirmed to exist by probing.
        """
        query = db.query(Lead).filter(Lead.id == lead_id)
        return LeadService._tenant_filter(query, tenant_id).first()

    @staticmethod
    def get_lead_by_id(db: Session, lead_id: int, tenant_id: Optional[int] = None) -> Optional[Lead]:
        """Get a lead by ID within the caller's tenant."""
        return LeadService._scoped(db, lead_id, tenant_id)

    @staticmethod
    def get_all_leads(db: Session, tenant_id: Optional[int] = None) -> List[Lead]:
        """Return all leads for optional tenant scope without pagination."""
        return LeadService._tenant_filter(db.query(Lead), tenant_id).all()
    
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
