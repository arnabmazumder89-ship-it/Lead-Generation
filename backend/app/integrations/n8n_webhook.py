import httpx
from typing import Dict, Any
from ..core.config import settings
import logging

logger = logging.getLogger(__name__)


class N8nWebhook:
    """Integration with n8n automation via webhook."""
    
    @staticmethod
    async def trigger_event(event: str, payload: Dict[str, Any]) -> bool:
        """
        Trigger an n8n webhook event.
        
        Args:
            event: Event type (e.g., "lead_created")
            payload: Event payload data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            webhook_payload = {
                "event": event,
                **payload
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    settings.N8N_WEBHOOK_URL,
                    json=webhook_payload,
                    timeout=5.0
                )
                
                if response.status_code == 200:
                    logger.info(f"✅ n8n webhook triggered: {event}")
                    return True
                else:
                    logger.warning(f"⚠️ n8n webhook failed with status {response.status_code}: {event}")
                    return False
                    
        except httpx.TimeoutException:
            logger.error(f"❌ n8n webhook timeout: {event}")
            return False
        except Exception as e:
            logger.error(f"❌ n8n webhook error: {event} - {str(e)}")
            return False
    
    @staticmethod
    async def send_cold_email(lead_data: Dict[str, Any], email_content: str, subject: str) -> bool:
        """
        Trigger n8n to send a cold email to a lead.
        
        Args:
            lead_data: Lead information (id, name, email, etc.)
            email_content: Email body content
            subject: Email subject line
            
        Returns:
            True if webhook triggered successfully
        """
        payload = {
            "lead_id": lead_data.get("id"),
            "lead_name": lead_data.get("name"),
            "lead_email": lead_data.get("email"),
            "email_subject": subject,
            "email_content": email_content,
            "lead_phone": lead_data.get("phone"),
            "lead_source": lead_data.get("source"),
            "company_size": lead_data.get("company_size"),
            "lead_score": lead_data.get("lead_score")
        }
        
        return await N8nWebhook.trigger_event("send_cold_email", payload)
    
    @staticmethod
    async def lead_created(lead_id: int, name: str, email: str, phone: str, source: str, lead_score: int = 0) -> bool:
        """
        Trigger lead_created event - matches automation_events specification.
        
        Expected actions:
        - send_welcome_email
        - notify_sales
        - schedule_follow_up
        """
        payload = {
            "lead_id": lead_id,
            "name": name,
            "email": email,
            "phone": phone,
            "source": source,
            "lead_score": lead_score
        }
        return await N8nWebhook.trigger_event("lead_created", payload)
    
    @staticmethod
    async def high_intent_lead(lead_id: int, name: str, email: str, lead_score: int, source: str) -> bool:
        """
        Trigger high_intent_lead event for leads with score >= 60.
        
        Expected actions:
        - send_demo_booking_email
        - alert_sales_priority
        """
        payload = {
            "lead_id": lead_id,
            "name": name,
            "email": email,
            "lead_score": lead_score,
            "source": source
        }
        return await N8nWebhook.trigger_event("high_intent_lead", payload)
