import json
from typing import Dict, Optional, Any, Callable
from functools import wraps
from openai import AzureOpenAI
from ..core.config import settings


def require_enabled(func: Callable) -> Callable:
    """Decorator to check if Azure OpenAI service is enabled before execution."""
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        if not self.enabled:
            return None
        return func(self, *args, **kwargs)
    return wrapper


class AzureOpenAIService:
    """Service for Azure OpenAI interactions with optimized error handling and response parsing."""
    
    def __init__(self):
        if settings.AZURE_OPENAI_API_KEY and settings.AZURE_OPENAI_ENDPOINT:
            self.client = AzureOpenAI(
                api_key=settings.AZURE_OPENAI_API_KEY,
                api_version=settings.AZURE_OPENAI_API_VERSION,
                azure_endpoint=settings.AZURE_OPENAI_ENDPOINT
            )
            self.deployment_name = settings.AZURE_OPENAI_DEPLOYMENT_NAME
            self.gpt4o_deployment = settings.AZURE_OPENAI_GPT4O_DEPLOYMENT
            self.gpt41_deployment = settings.AZURE_OPENAI_GPT41_DEPLOYMENT
            self.vision_deployment = settings.AZURE_OPENAI_VISION_DEPLOYMENT
            self.enabled = True
        else:
            self.enabled = False
            self.client = None
    
    def _generate_content(
        self, 
        prompt: str, 
        deployment: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> Optional[str]:
        """
        Internal method to generate content with unified error handling.
        
        Args:
            prompt: The prompt to send to Azure OpenAI
            deployment: Specific deployment to use (defaults to main deployment)
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate
            
        Returns:
            Generated text or None on error
        """
        if not self.enabled:
            print("Azure OpenAI service is not enabled")
            return None
            
        try:
            deployment_name = deployment or self.deployment_name
            if not deployment_name:
                print(f"No deployment name configured. deployment={deployment}, self.deployment_name={self.deployment_name}")
                return None
            
            print(f"Calling Azure OpenAI with deployment: {deployment_name}, max_tokens: {max_tokens}")
            response = self.client.chat.completions.create(
                model=deployment_name,
                messages=[
                    {"role": "system", "content": "You are a helpful AI assistant specialized in sales and marketing."},
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=max_tokens
            )
            content = response.choices[0].message.content
            print(f"Azure OpenAI response received: {len(content) if content else 0} characters")
            return content
        except Exception as e:
            print(f"Azure OpenAI error: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _parse_json_response(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Parse JSON response from Azure OpenAI, handling markdown code blocks.
        
        Args:
            text: Raw text response from Azure OpenAI
            
        Returns:
            Parsed JSON dict, list, or None on error
        """
        if not text:
            print("No text provided to parse")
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
            
            parsed = json.loads(cleaned_text.strip())
            if isinstance(parsed, dict):
                print(f"Successfully parsed JSON object with keys: {list(parsed.keys())}")
            elif isinstance(parsed, list):
                print(f"Successfully parsed JSON array with {len(parsed)} items")
            return parsed
        except json.JSONDecodeError as e:
            print(f"JSON parsing error: {e}")
            print(f"Raw text (first 500 chars): {text[:500]}")
            return None
    
    @require_enabled
    def analyze_lead_quality(self, lead_data: Dict) -> Optional[Dict]:
        """
        Analyze lead quality using Azure OpenAI.
        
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
    "estimated_value": "potential deal size estimate",
    "next_steps": ["immediate action item 1", "action item 2"]
}}"""
        
        response = self._generate_content(prompt)
        if response:
            return self._parse_json_response(response)
        return None
    
    @require_enabled
    def generate_outreach_message(self, lead_data: Dict, template_type: str = "cold_email") -> Optional[str]:
        """
        Generate personalized outreach message.
        
        Args:
            lead_data: Dictionary containing lead information
            template_type: Type of message to generate
            
        Returns:
            Generated message text or None on error
        """
        prompt = f"""Generate a personalized {template_type} for this lead:

Lead Information:
- Name: {lead_data.get('name', 'N/A')}
- Company: {lead_data.get('company', 'N/A')}
- Industry: {lead_data.get('industry', 'N/A')}
- Pain Points: {lead_data.get('pain_points', 'N/A')}

Create a compelling, personalized message that:
1. Addresses their specific pain points
2. Demonstrates value
3. Has a clear call-to-action
4. Is professional but conversational
5. Is not too long (3-4 paragraphs max)

Generate the message:"""
        
        return self._generate_content(prompt)
    
    @require_enabled
    def suggest_follow_up_strategy(self, interaction_history: list) -> Optional[Dict]:
        """
        Suggest follow-up strategy based on interaction history.
        
        Args:
            interaction_history: List of previous interactions
            
        Returns:
            Dict with follow-up recommendations
        """
        history_text = "\n".join([
            f"- {i.get('date', 'N/A')}: {i.get('type', 'N/A')} - {i.get('notes', 'N/A')}"
            for i in interaction_history
        ])
        
        prompt = f"""Based on this interaction history, suggest a follow-up strategy:

Interaction History:
{history_text}

Provide recommendations in this JSON format:
{{
    "recommended_timing": "when to follow up (e.g., '2-3 days', '1 week')",
    "recommended_channel": "email|phone|linkedin|other",
    "key_talking_points": ["point 1", "point 2", "point 3"],
    "tone": "professional|casual|urgent",
    "objective": "what to achieve with this follow-up",
    "template_suggestion": "brief outline of the message"
}}"""
        
        response = self._generate_content(prompt)
        if response:
            return self._parse_json_response(response)
        return None
    
    @require_enabled
    def analyze_conversation(self, conversation_text: str) -> Optional[Dict]:
        """
        Analyze a conversation or email thread.
        
        Args:
            conversation_text: The conversation text to analyze
            
        Returns:
            Dict with analysis results
        """
        prompt = f"""Analyze this conversation and extract key insights:

Conversation:
{conversation_text}

Provide analysis in this JSON format:
{{
    "sentiment": "positive|neutral|negative",
    "key_topics": ["topic 1", "topic 2"],
    "action_items": ["action 1", "action 2"],
    "objections_raised": ["objection 1", "objection 2"],
    "buying_signals": ["signal 1", "signal 2"],
    "recommended_response": "how to respond effectively",
    "deal_stage": "prospecting|qualification|proposal|negotiation|closed"
}}"""
        
        response = self._generate_content(prompt)
        if response:
            return self._parse_json_response(response)
        return None
    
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
            "model": self.deployment_name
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
            "model": self.deployment_name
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
        
        response_text = self._generate_content(prompt, max_tokens=4000)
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
        
        print(f"Finding web leads for: {product_description[:100]}...")
        response_text = self._generate_content(prompt, max_tokens=4000)
        if not response_text:
            print("Failed to generate content from Azure OpenAI")
            return None
        
        print(f"Parsing response for web leads...")
        result = self._parse_json_response(response_text)
        if result:
            print(f"Successfully parsed web leads: {len(result.get('target_companies', []))} companies found")
        else:
            print("Failed to parse JSON response from Azure OpenAI")
        return result
