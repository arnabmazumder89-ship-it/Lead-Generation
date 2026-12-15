from typing import Dict, Optional, Any
from ..core.config import settings
from .gemini_service import GeminiService
from .azure_openai_service import AzureOpenAIService
from .openai_service import OpenAIService
from .ollama_service import OllamaService

VALID_PROVIDERS = ("openai", "gemini", "azure_openai", "ollama")


class UnifiedAIService:
    """
    Unified AI service that automatically switches between OpenAI, Gemini, and Azure OpenAI.
    Intelligently selects the best available provider based on API key configuration.
    Provides a consistent interface regardless of the underlying AI provider.
    """
    
    def __init__(self, preferred_provider: Optional[str] = None):
        """
        Initialize the AI service with automatic provider selection.
        
        Args:
            preferred_provider: Optional preferred provider ("openai", "gemini", or "azure_openai")
                               If None, uses settings.AI_PROVIDER
        """
        self.preferred_provider = (preferred_provider or settings.AI_PROVIDER).lower()
        
        # Initialize all services
        self.openai_service = OpenAIService()
        self.gemini_service = GeminiService()
        self.azure_openai_service = AzureOpenAIService()
        self.ollama_service = OllamaService()

        # Store availability status
        self.available_providers = {
            "openai": self.openai_service.enabled,
            "gemini": self.gemini_service.enabled,
            "azure_openai": self.azure_openai_service.enabled,
            "ollama": self.ollama_service.enabled,
        }
        
        # Select active service with intelligent fallback
        self.active_service = None
        self.active_provider_name = None
        self.enabled = False
        
        self._select_provider()
    
    def _select_provider(self):
        """Select the best available AI provider with smart fallback."""
        # Try preferred provider first
        if self.preferred_provider == "ollama" and self.ollama_service.enabled:
            self.active_service = self.ollama_service
            self.active_provider_name = "ollama"
            self.enabled = True
        elif self.preferred_provider == "openai" and self.openai_service.enabled:
            self.active_service = self.openai_service
            self.active_provider_name = "openai"
            self.enabled = True
        elif self.preferred_provider == "azure_openai" and self.azure_openai_service.enabled:
            self.active_service = self.azure_openai_service
            self.active_provider_name = "azure_openai"
            self.enabled = True
        elif self.preferred_provider == "gemini" and self.gemini_service.enabled:
            self.active_service = self.gemini_service
            self.active_provider_name = "gemini"
            self.enabled = True
        # Fallback: try any available service
        elif self.openai_service.enabled:
            self.active_service = self.openai_service
            self.active_provider_name = "openai"
            self.enabled = True
            print(f"⚠️ Preferred provider '{self.preferred_provider}' not available, using OpenAI")
        elif self.azure_openai_service.enabled:
            self.active_service = self.azure_openai_service
            self.active_provider_name = "azure_openai"
            self.enabled = True
            print(f"⚠️ Preferred provider '{self.preferred_provider}' not available, using Azure OpenAI")
        elif self.gemini_service.enabled:
            self.active_service = self.gemini_service
            self.active_provider_name = "gemini"
            self.enabled = True
            print(f"⚠️ Preferred provider '{self.preferred_provider}' not available, using Gemini")
        elif self.ollama_service.enabled:
            self.active_service = self.ollama_service
            self.active_provider_name = "ollama"
            self.enabled = True
            print(f"⚠️ Preferred provider '{self.preferred_provider}' not available, using Ollama")
        else:
            self.active_service = None
            self.active_provider_name = None
            self.enabled = False
            print("❌ No AI providers available. Set AI_PROVIDER=ollama with Ollama running, or configure OPENAI_API_KEY / GEMINI_API_KEY / AZURE_OPENAI_API_KEY")
    
    def switch_provider(self, provider: str) -> bool:
        """
        Dynamically switch to a different AI provider.
        
        Args:
            provider: Provider name ("openai", "gemini", or "azure_openai")
            
        Returns:
            True if switch was successful, False otherwise
        """
        provider = provider.lower()

        if provider not in VALID_PROVIDERS:
            print(f"❌ Invalid provider: {provider}. Use one of {', '.join(VALID_PROVIDERS)}")
            return False
        
        if not self.available_providers.get(provider):
            print(f"❌ Provider '{provider}' is not configured or unavailable")
            return False
        
        self.preferred_provider = provider
        old_provider = self.active_provider_name
        self._select_provider()
        
        if self.active_provider_name == provider:
            print(f"✅ Switched from {old_provider} to {provider}")
            return True
        
        return False
    
    def get_provider_status(self) -> Dict[str, Any]:
        """
        Get status of all AI providers.
        
        Returns:
            Dict with provider availability and active provider
        """
        return {
            "active_provider": self.active_provider_name,
            "enabled": self.enabled,
            "available_providers": self.available_providers,
            "providers": {
                "openai": {
                    "available": self.openai_service.enabled,
                    "configured": bool(settings.OPENAI_API_KEY)
                },
                "gemini": {
                    "available": self.gemini_service.enabled,
                    "configured": bool(settings.GEMINI_API_KEY)
                },
                "azure_openai": {
                    "available": self.azure_openai_service.enabled,
                    "configured": bool(settings.AZURE_OPENAI_API_KEY and settings.AZURE_OPENAI_ENDPOINT)
                },
                "ollama": {
                    "available": self.ollama_service.enabled,
                    "configured": True,  # no key; availability is the real signal
                    "model": settings.OLLAMA_MODEL,
                    "base_url": settings.OLLAMA_BASE_URL,
                }
            }
        }
    
    def _generate_content(self, prompt: str) -> Optional[str]:
        """Generate content using the active AI service."""
        if not self.enabled:
            return None
        return self.active_service._generate_content(prompt)
    
    def _parse_json_response(self, text: str) -> Optional[Dict[str, Any]]:
        """Parse JSON response using the active AI service."""
        if not self.enabled:
            return None
        return self.active_service._parse_json_response(text)
    
    def analyze_lead_quality(self, lead_data: Dict) -> Optional[Dict]:
        """
        Analyze lead quality using the active AI service.
        
        Args:
            lead_data: Dictionary containing lead information
            
        Returns:
            Dict with AI analysis including quality_score, insights, and recommendations
        """
        if not self.enabled:
            return None
        return self.active_service.analyze_lead_quality(lead_data)
    
    def generate_outreach_message(self, lead_data: Dict, template_type: str = "cold_email") -> Optional[str]:
        """
        Generate personalized outreach message.
        
        Args:
            lead_data: Dictionary containing lead information
            template_type: Type of message to generate
            
        Returns:
            Generated message text or None on error
        """
        if not self.enabled:
            return None
        return self.active_service.generate_outreach_message(lead_data, template_type)
    
    def suggest_follow_up_strategy(self, interaction_history: list) -> Optional[Dict]:
        """
        Suggest follow-up strategy based on interaction history.
        
        Args:
            interaction_history: List of previous interactions
            
        Returns:
            Dict with follow-up recommendations
        """
        if not self.enabled:
            return None
        return self.active_service.suggest_follow_up_strategy(interaction_history)
    
    def analyze_conversation(self, conversation_text: str) -> Optional[Dict]:
        """
        Analyze a conversation or email thread.
        
        Args:
            conversation_text: The conversation text to analyze
            
        Returns:
            Dict with analysis results
        """
        if not self.enabled:
            return None
        return self.active_service.analyze_conversation(conversation_text)
    
    def get_active_provider(self) -> str:
        """Get the name of the currently active AI provider."""
        if not self.enabled:
            return "none"
        if self.active_service == self.openai_service:
            return "openai"
        elif self.active_service == self.azure_openai_service:
            return "azure_openai"
        elif self.active_service == self.gemini_service:
            return "gemini"
        elif self.active_service == self.ollama_service:
            return "ollama"
        return "unknown"
    
    def analyze_pain_point(self, pain_point_text: str) -> Optional[Dict]:
        """
        Analyze a pain point description to extract insights.
        
        Args:
            pain_point_text: The pain point description from lead
            
        Returns:
            Dict with categorization and insights
        """
        if not self.enabled:
            return None
        return self.active_service.analyze_pain_point(pain_point_text)
    
    def generate_personalized_response(self, lead_data: Dict, context: str = "welcome") -> Optional[str]:
        """
        Generate a personalized response/email for a lead.
        
        Args:
            lead_data: Dictionary containing lead information
            context: Context for the message (welcome, follow_up, demo_confirmation, etc.)
            
        Returns:
            Generated message text or None on error
        """
        if not self.enabled:
            return None
        return self.active_service.generate_personalized_response(lead_data, context)
    
    def suggest_next_action(self, lead_data: Dict, status: str) -> Optional[Dict]:
        """
        Suggest the next best action for a lead based on their data and status.
        
        Args:
            lead_data: Dictionary containing lead information
            status: Current lead status
            
        Returns:
            Dict with suggested actions
        """
        if not self.enabled:
            return None
        return self.active_service.suggest_next_action(lead_data, status)
    
    def search_leads(self, query: str, leads_data: list) -> Optional[Dict]:
        """
        Use AI to search and filter leads based on natural language query.
        
        Args:
            query: Natural language search query (e.g., "high-value enterprise leads")
            leads_data: List of all lead dictionaries to search through
            
        Returns:
            Dict with matching lead IDs and explanation
        """
        if not self.enabled:
            return None
        return self.active_service.search_leads(query, leads_data)
    
    def find_web_leads(self, product_description: str, target_criteria: str = None) -> Optional[Dict]:
        """
        Use AI to identify potential leads and target markets for your product.
        
        Args:
            product_description: Description of your product/service
            target_criteria: Optional specific criteria (industry, company size, location, etc.)
            
        Returns:
            Dict with lead suggestions, industries, search strategies, and company profiles
        """
        if not self.enabled:
            return None
        return self.active_service.find_web_leads(product_description, target_criteria)
