from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Enum as SQLEnum, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from ..core.time_utils import utcnow
from ..database.base import Base
from ..database.types import JSONType


class AIConversationType(str, enum.Enum):
    """Type of AI conversation."""
    LEAD_ANALYSIS = "lead_analysis"
    EMAIL_GENERATION = "email_generation"
    PAIN_POINT_ANALYSIS = "pain_point_analysis"
    NEXT_ACTION = "next_action"
    LEAD_SEARCH = "lead_search"
    WEB_LEAD_FINDER = "web_lead_finder"
    CONTENT_GENERATION = "content_generation"
    LEAD_ENRICHMENT = "lead_enrichment"
    SENTIMENT_ANALYSIS = "sentiment_analysis"


class AIConversation(Base):
    """
    Store AI conversation history per tenant.
    Tracks all AI interactions for analytics and replay.
    """
    __tablename__ = "ai_conversations"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Conversation Details
    conversation_type = Column(SQLEnum(AIConversationType), nullable=False, index=True)
    title = Column(String(255), nullable=True)  # Auto-generated or user-defined
    
    # Message Thread
    messages = Column(JSONType, default=[])  # Array of {role, content, timestamp}
    
    # Context
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True)  # If related to a lead
    context_data = Column(JSONType, default={})  # Additional context
    
    # Metadata
    tokens_used = Column(Integer, default=0)
    model_used = Column(String(100), default="gemini-pro")
    cost_usd = Column(Integer, default=0)  # In cents
    
    # Status
    is_active = Column(Boolean, default=True)
    is_starred = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    last_message_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="ai_conversations")
    user = relationship("User", back_populates="ai_conversations")
    lead = relationship("Lead", back_populates="ai_conversations")

    def __repr__(self):
        return f"<AIConversation {self.id} - {self.conversation_type}>"

    def add_message(self, role: str, content: str):
        """Add a message to the conversation."""
        if not self.messages:
            self.messages = []
        
        message = {
            "role": role,  # "user" or "assistant"
            "content": content,
            "timestamp": utcnow().isoformat()
        }
        self.messages.append(message)
        self.last_message_at = utcnow()
        self.updated_at = utcnow()


class AIUsageLog(Base):
    """
    Track AI usage per tenant for billing and analytics.
    """
    __tablename__ = "ai_usage_logs"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Request Details
    endpoint = Column(String(255), nullable=False)  # /ai/analyze-lead, etc.
    conversation_type = Column(SQLEnum(AIConversationType), nullable=True)
    conversation_id = Column(Integer, ForeignKey("ai_conversations.id"), nullable=True)
    
    # Usage Metrics
    tokens_used = Column(Integer, default=0)
    model_used = Column(String(100), default="gemini-pro")
    response_time_ms = Column(Integer, default=0)
    cost_usd = Column(Integer, default=0)  # In cents
    
    # Request/Response
    request_data = Column(JSONType, default={})
    response_summary = Column(Text, nullable=True)
    
    # Status
    success = Column(Boolean, default=True)
    error_message = Column(Text, nullable=True)
    
    # Timestamp
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="ai_usage_logs")
    user = relationship("User", back_populates="ai_usage_logs")
    conversation = relationship("AIConversation")

    def __repr__(self):
        return f"<AIUsageLog {self.id} - {self.endpoint}>"
