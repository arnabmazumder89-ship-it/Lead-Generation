from google import genai
from google.genai import types
import json
from typing import Dict, Optional, Any, Callable
from functools import wraps
from ..core.config import settings


def require_enabled(func: Callable) -> Callable:
    """Decorator to check if Gemini service is enabled before execution."""
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        if not self.enabled:
            return None
        return func(self, *args, **kwargs)
    return wrapper


class GeminiService:
    """Service for Google Gemini AI interactions with optimized error handling and response parsing."""
    
    MODEL_NAME = 'gemini-2.0-flash-exp'
    
    def __init__(self):
        if settings.GEMINI_API_KEY:
            self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
            self.enabled = True
        else:
            self.client = None
            self.enabled = False
    
    def _generate_content(self, prompt: str) -> Optional[str]:
        """
        Internal method to generate content with unified error handling.
        
        Args:
            prompt: The prompt to send to Gemini
            
        Returns:
            Generated text or None on error
        """
        try:
            response = self.client.models.generate_content(
                model=self.MODEL_NAME,
                contents=prompt
            )
            return response.text
        except Exception as e:
            print(f"Gemini API error: {e}")
            return None
    
    def _parse_json_response(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Parse JSON response from Gemini, handling markdown code blocks.
        
        Args:
            text: Raw text response from Gemini
            
        Returns:
            Parsed JSON dict, list, or None on error
        """
        if not text:
            return None
        
        try:
            cleaned_text = text.strip()
            
            # Find and extract content from code blocks
            json_start = cleaned_text.find("```json")
            code_start = cleaned_text.find("```")
            
            if json_start != -1:
                # Found ```json marker - extract everything after it
                cleaned_text = cleaned_text[json_start + 7:].strip()
            elif code_start != -1:
                # Found ``` marker without json - extract everything after it
                cleaned_text = cleaned_text[code_start + 3:].strip()
            
            # Remove trailing ``` if present
            code_end = cleaned_text.rfind("```")
            if code_end != -1:
                cleaned_text = cleaned_text[:code_end].strip()
            
            # Find the first { or [ and last } or ] to extract just the JSON
            first_brace = cleaned_text.find("{")
            first_bracket = cleaned_text.find("[")
            last_brace = cleaned_text.rfind("}")
            last_bracket = cleaned_text.rfind("]")
            
            # Determine if it's an object or array and extract the JSON portion
            if first_bracket != -1 and (first_brace == -1 or first_bracket < first_brace):
                # It's an array
                if first_bracket != -1 and last_bracket != -1 and last_bracket > first_bracket:
                    cleaned_text = cleaned_text[first_bracket:last_bracket + 1]
            elif first_brace != -1 and last_brace != -1 and last_brace > first_brace:
                # It's an object
                cleaned_text = cleaned_text[first_brace:last_brace + 1]
            
            return json.loads(cleaned_text.strip())
        except json.JSONDecodeError:
            return None
    
    @require_enabled
    def analyze_lead_quality(self, lead_data: Dict) -> Optional[Dict]:
        """
        Analyze lead quality using Gemini AI.
        
        Args:
            lead_data: Dictionary containing lead information
            
        Returns:
            Dict with AI analysis including quality_score, insights, and recommendations
        """
        prompt = f"""Analyze this sales lead and provide insights:

Lead Information:
- Name: {lead_data.get('name', 'N/A')}
- Email: {lead_data.get('email', 'N/A')}
- Phone: {lead_data.get('phone', 'N/A')}
- Source: {lead_data.get('source', 'N/A')}
- Company Size: {lead_data.get('company_size', 'N/A')} employees
- Current Lead Score: {lead_data.get('lead_score', 0)}/100

Provide a brief analysis in this JSON format:
{{
    "quality_assessment": "high|medium|low",
    "key_insights": "2-3 sentence analysis of lead quality",
    "recommended_approach": "specific recommendation for sales team",
    "priority_level": "urgent|high|medium|low",
    "estimated_close_probability": "percentage as number only"
}}

Focus on actionable insights for the sales team."""
        
        response_text = self._generate_content(prompt)
        if not response_text:
            return None
        
        return {
            "ai_analysis": response_text,
            "model": self.MODEL_NAME
        }
    
    def analyze_pain_point(self, pain_point_text: str) -> Optional[Dict]:
        """
        Analyze a pain point description to extract insights.
        
        Args:
            pain_point_text: The pain point description from lead
            
        Returns:
            Dict with categorization and insights
        """
    @require_enabled
    def analyze_pain_point(self, pain_point_text: str) -> Optional[Dict]:
        """
        Analyze a pain point description to extract insights.
        
        Args:
            pain_point_text: The pain point description from lead
            
        Returns:
            Dict with categorization and insights
        """
        if not pain_point_text:
            return None
        
        prompt = f"""Analyze this customer pain point and categorize it:

Pain Point: "{pain_point_text}"

Provide analysis in this JSON format:
{{
    "category": "automation|crm|sales_process|data_management|efficiency|other",
    "urgency_level": "critical|high|medium|low",
    "complexity": "simple|moderate|complex",
    "suggested_solution": "brief 1-2 sentence solution recommendation",
    "estimated_value": "high|medium|low",
    "key_keywords": ["keyword1", "keyword2", "keyword3"]
}}

Be concise and actionable."""
        
        response_text = self._generate_content(prompt)
        if not response_text:
            return None
        
        return {
            "pain_point_analysis": response_text,
            "original_text": pain_point_text,
            "model": self.MODEL_NAME
        }
    
    @require_enabled
    def generate_personalized_response(self, lead_data: Dict, context: str = "welcome") -> Optional[str]:
        """
        Generate a personalized response/email for a lead.
        
        Args:
            lead_data: Dictionary containing lead information
            context: Context for the message (welcome, follow_up, demo_confirmation, etc.)
            
        Returns:
            Generated message text or None on error
        """
        prompt = f"""Generate a personalized {context} email for this lead:

Lead Information:
- Name: {lead_data.get('name', 'N/A')}
- Company Size: {lead_data.get('company_size', 'N/A')} employees
- Source: {lead_data.get('source', 'N/A')}
- Pain Point: {lead_data.get('pain_point', 'N/A')}

Context: {context}

Create a professional, personalized email that:
1. Addresses them by name
2. References their specific context
3. Is warm and conversational
4. Has a clear purpose
5. Includes a call-to-action
6. Is 3-4 paragraphs max

Generate the email body (no subject line):"""
        
        return self._generate_content(prompt)
    
    @require_enabled
    def suggest_next_action(self, lead_data: Dict, status: str) -> Optional[Dict]:
        """
        Suggest the next best action for a lead based on their data and status.
        
        Args:
            lead_data: Dictionary containing lead information
            status: Current lead status
            
        Returns:
            Dict with suggested actions
        """
        prompt = f"""Based on this lead information, suggest the next best sales action:

Status: {status}
Lead Score: {lead_data.get('lead_score', 0)}/100
Source: {lead_data.get('source', 'N/A')}
Company Size: {lead_data.get('company_size', 'N/A')} employees
Days Since Created: {lead_data.get('days_since_created', 0)}

Provide recommendation in JSON format:
{{
    "primary_action": "specific action to take",
    "timing": "when to do it (e.g., 'within 1 hour', 'today', 'this week')",
    "talking_points": ["point1", "point2", "point3"],
    "success_probability": "percentage as number only",
    "alternative_action": "backup plan if primary doesn't work"
}}

Be specific and actionable."""
        
        response_text = self._generate_content(prompt)
        if not response_text:
            return None
        
        return {
            "suggestions": response_text,
            "model": self.MODEL_NAME
        }
    
    @require_enabled
    def search_leads(self, query: str, leads_data: list) -> Optional[Dict]:
        """
        Use AI to search and filter leads based on natural language query.
        
        Args:
            query: Natural language search query (e.g., "high-value enterprise leads")
            leads_data: List of all lead dictionaries to search through
            
        Returns:
            Dict with matching lead IDs and explanation
        """
        # Create a simplified version of leads for the prompt
        leads_summary = [
            {
                "id": lead.get('id'),
                "name": lead.get('name'),
                "email": lead.get('email'),
                "source": lead.get('source'),
                "status": lead.get('status'),
                "company_size": lead.get('company_size'),
                "lead_score": lead.get('lead_score'),
                "notes": lead.get('notes', '')[:100] if lead.get('notes') else ''
            }
            for lead in leads_data
        ]
        
        prompt = f"""You are a smart lead search assistant. Analyze this search query and return the IDs of leads that match.

Search Query: "{query}"

Available Leads:
{leads_summary}

Based on the query, identify which leads match. Consider:
- Status (NEW, CONTACTED, QUALIFIED, CONVERTED, LOST)
- Company size (1-10, 11-50, 51-200, 201-500, 500+)
- Lead score (0-100)
- Source (Website, Referral, LinkedIn, etc.)
- Keywords in notes
- Email domain patterns

Return ONLY a JSON object with this exact format:
{{
    "matching_lead_ids": [1, 5, 12],
    "explanation": "Brief explanation of why these leads match",
    "match_count": 3
}}

If no leads match, return empty array for matching_lead_ids."""
        
        response_text = self._generate_content(prompt)
        if not response_text:
            return None
        
        return self._parse_json_response(response_text)
    
    @require_enabled
    def find_web_leads(self, product_description: str, target_criteria: str = None) -> Optional[Dict]:
        """
        Use AI to identify potential leads and target markets for your product.
        
        Args:
            product_description: Description of your product/service
            target_criteria: Optional specific criteria (industry, company size, location, etc.)
            
        Returns:
            Dict with lead suggestions, industries, search strategies, and company profiles
        """
        prompt = f"""You are a B2B lead generation expert. Based on this product/service, identify ideal customer profiles and suggest specific companies to target.

Product/Service Description:
{product_description}

{f"Target Criteria: {target_criteria}" if target_criteria else ""}

Provide a comprehensive lead generation strategy in this JSON format:
{{
    "ideal_customer_profile": {{
        "company_size": "e.g., 50-500 employees",
        "industries": ["Industry 1", "Industry 2", "Industry 3"],
        "job_titles": ["Decision Maker 1", "Decision Maker 2"],
        "pain_points": ["Pain point 1", "Pain point 2"],
        "budget_range": "Estimated budget range"
    }},
    "target_companies": [
        {{
            "name": "Company Name",
            "industry": "Industry",
            "why_good_fit": "Explanation",
            "estimated_employees": "50-200",
            "potential_contact": "CEO/CTO/etc"
        }}
    ],
    "search_strategies": [
        "LinkedIn search: [specific query]",
        "Google search: [specific query]",
        "Industry events: [suggestions]"
    ],
    "value_propositions": [
        "Value prop for industry 1",
        "Value prop for industry 2"
    ],
    "outreach_channels": [
        "LinkedIn with personalized message",
        "Cold email with specific subject line",
        "Industry-specific forums"
    ]
}}

Suggest 5-10 real or realistic company names that would be ideal customers."""
        
        response_text = self._generate_content(prompt)
        if not response_text:
            return None
        
        return self._parse_json_response(response_text)


# Create singleton instance
gemini_service = GeminiService()