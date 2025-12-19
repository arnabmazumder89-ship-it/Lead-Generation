from typing import Optional, Dict, Any, List
import json
from datetime import datetime
from ..models.ai_conversation import AIConversationType


class AdvancedAIService:
    """
    Advanced AI features for tenant-specific operations.
    Includes lead enrichment, content generation, sentiment analysis, platform search, etc.
    Works with both Gemini and Azure OpenAI through unified service.
    """
    
    def __init__(self, ai_service):
        """
        Initialize with a unified AI service (supports both Gemini and Azure OpenAI).
        
        Args:
            ai_service: UnifiedAIService instance or GeminiService instance (backward compatible)
        """
        self.ai = ai_service
    
    def search_leads_on_platforms(
        self,
        query: str,
        platforms: List[str] = None,
        max_results: int = 50,
        auto_import: bool = True,
        target_criteria: str = None
    ) -> Optional[Dict[str, Any]]:
        """
        Search for leads across multiple platforms including LinkedIn.
        
        Args:
            query: Natural language search query (e.g., "software engineers in San Francisco")
            platforms: List of platforms to search. Defaults to ["linkedin", "apollo"]
            max_results: Maximum results per platform
            auto_import: Auto-import found leads to database
            target_criteria: Optional specific criteria to filter leads (industry, company size, location, job title, etc.)
            
        Returns:
            Dict with search results and import statistics
        """
        from ..integrations.platform_integrations import (
            LinkedInIntegration,
            ApolloIntegration,
            get_available_platforms
        )
        
        if platforms is None:
            platforms = ["linkedin", "apollo"]
        
        # If target_criteria is provided, enhance the query with AI
        enhanced_query = query
        if target_criteria and self.ai.enabled:
            criteria_prompt = f"""Given this search query: "{query}"
And these target criteria: "{target_criteria}"

Create an enhanced search query that incorporates both. Return just the enhanced query text, no JSON.
Make it specific and actionable for finding leads on professional platforms."""
            
            enhanced_response = self.ai._generate_content(criteria_prompt)
            if enhanced_response:
                enhanced_query = enhanced_response.strip()
        
        results = {
            "searched_platforms": [],
            "total_found": 0,
            "leads_by_platform": {},
            "errors": [],
            "query": query,
            "enhanced_query": enhanced_query if target_criteria else None,
            "target_criteria": target_criteria
        }
        
        available = get_available_platforms()
        
        # Use enhanced query if available, otherwise use original
        search_query = enhanced_query if target_criteria else query
        
        # Search LinkedIn
        if "linkedin" in platforms and available.get("linkedin", {}).get("configured"):
            try:
                linkedin = LinkedInIntegration()
                linkedin_leads = linkedin.search_people(keyword=search_query, limit=max_results)
                
                # Filter results based on target_criteria if provided
                if target_criteria and linkedin_leads:
                    linkedin_leads = self._filter_leads_by_criteria(linkedin_leads, target_criteria)
                
                results["leads_by_platform"]["linkedin"] = linkedin_leads
                results["total_found"] += len(linkedin_leads)
                results["searched_platforms"].append("linkedin")
            except Exception as e:
                results["errors"].append(f"LinkedIn: {str(e)}")
        
        # Search Apollo
        if "apollo" in platforms and available.get("apollo", {}).get("configured"):
            try:
                apollo = ApolloIntegration()
                # Extract job titles from enhanced query using AI
                title_prompt = f"""Extract job titles from this search query: "{search_query}"
{f'Also consider these criteria: {target_criteria}' if target_criteria else ''}
Return as JSON array of titles. Example: ["CEO", "CTO", "VP Sales"]
If no specific titles, return general ones based on context."""
                
                title_response = self.ai._generate_content(title_prompt)
                titles = ["CEO", "CTO"]  # Default
                if title_response:
                    parsed = self.ai._parse_json_response(title_response)
                    if isinstance(parsed, list):
                        titles = parsed
                
                apollo_leads = apollo.search_people(titles=titles, page=1, per_page=max_results)
                
                # Filter results based on target_criteria if provided
                if target_criteria and apollo_leads:
                    apollo_leads = self._filter_leads_by_criteria(apollo_leads, target_criteria)
                results["leads_by_platform"]["apollo"] = apollo_leads
                results["total_found"] += len(apollo_leads)
                results["searched_platforms"].append("apollo")
            except Exception as e:
                results["errors"].append(f"Apollo: {str(e)}")
        
        results["auto_import_enabled"] = auto_import
        
        return results
    
    def _filter_leads_by_criteria(
        self,
        leads: List[Dict[str, Any]],
        target_criteria: str
    ) -> List[Dict[str, Any]]:
        """
        Filter leads using AI to match target criteria.
        
        Args:
            leads: List of lead dictionaries
            target_criteria: Criteria to filter by
            
        Returns:
            Filtered list of leads that match criteria
        """
        if not self.ai.enabled or not leads:
            return leads
        
        # Use AI to evaluate each lead against criteria
        filtered_leads = []
        
        for lead in leads[:50]:  # Limit to avoid too many AI calls
            # Create a summary of the lead
            lead_summary = f"""
Name: {lead.get('name', 'N/A')}
Title: {lead.get('title', 'N/A')}
Company: {lead.get('company', 'N/A')}
Industry: {lead.get('industry', 'N/A')}
Location: {lead.get('location', 'N/A')}
Company Size: {lead.get('company_size', 'N/A')}
"""
            
            evaluation_prompt = f"""Does this lead match the target criteria?

Lead:
{lead_summary}

Target Criteria:
{target_criteria}

Answer with JSON: {{"matches": true/false, "reason": "brief explanation"}}"""
            
            response = self.ai._generate_content(evaluation_prompt)
            if response:
                result = self.ai._parse_json_response(response)
                if result and result.get("matches", False):
                    filtered_leads.append(lead)
        
        return filtered_leads
    
    def enrich_lead(self, lead_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Enrich lead with additional information using AI.
        Finds company info, industry insights, potential pain points, etc.
        """
        if not self.ai.enabled:
            return None
        
        prompt = f"""Enrich this lead with additional business intelligence:

Lead Information:
- Name: {lead_data.get('name')}
- Company: {lead_data.get('company', 'Unknown')}
- Email: {lead_data.get('email')}
- Phone: {lead_data.get('phone')}
- Industry: {lead_data.get('industry', 'Unknown')}

Provide enrichment data in JSON format:
{{
    "company_info": {{
        "industry": "exact industry name",
        "company_size_estimate": "small/medium/large/enterprise",
        "headquarters_location": "city, country",
        "business_model": "B2B/B2C/B2B2C",
        "tech_stack": ["likely technologies used"]
    }},
    "decision_maker_profile": {{
        "likely_title": "estimated job title",
        "seniority_level": "individual contributor/manager/director/vp/c-level",
        "responsibilities": ["key responsibilities"],
        "pain_points": ["likely pain points"]
    }},
    "engagement_strategy": {{
        "best_contact_time": "time of day",
        "communication_style": "formal/casual/technical",
        "key_talking_points": ["what to discuss"],
        "value_propositions": ["how we can help"]
    }},
    "competitive_landscape": {{
        "likely_current_solutions": ["tools they might use"],
        "switching_barriers": ["obstacles to change"],
        "competitive_advantages": ["why choose us"]
    }},
    "success_probability": {{
        "score": 0-100,
        "reasoning": "why this score",
        "next_best_actions": ["recommended steps"]
    }}
}}"""
        
        response = self.ai._generate_content(prompt)
        if response:
            return self.ai._parse_json_response(response)
        return None
    
    def generate_content(
        self, 
        content_type: str,
        topic: str,
        tone: str = "professional",
        length: str = "medium",
        target_audience: str = "business professionals"
    ) -> Optional[str]:
        """
        Generate marketing/sales content using AI.
        Types: email, blog_post, social_media, case_study, sales_script
        """
        if not self.ai.enabled:
            return None
        
        length_guide = {
            "short": "1-2 paragraphs",
            "medium": "3-5 paragraphs",
            "long": "6-10 paragraphs"
        }
        
        prompt = f"""Generate {content_type} content:

Topic: {topic}
Tone: {tone}
Length: {length_guide.get(length, '3-5 paragraphs')}
Target Audience: {target_audience}

Requirements:
1. Engaging and persuasive
2. Clear value proposition
3. Call to action
4. Professional formatting
5. SEO-friendly (if applicable)

Generate the content:"""
        
        return self.ai._generate_content(prompt)
    
    def analyze_sentiment(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Analyze sentiment of email, message, or feedback.
        Returns sentiment score, emotions, urgency level.
        """
        if not self.ai.enabled:
            return None
        
        prompt = f"""Analyze the sentiment and emotional tone of this text:

Text: "{text}"

Provide analysis in JSON format:
{{
    "sentiment": "positive/neutral/negative",
    "sentiment_score": 0-100,
    "emotions": ["detected emotions"],
    "urgency_level": "low/medium/high/urgent",
    "key_themes": ["main topics discussed"],
    "intent": "what the sender wants",
    "suggested_response_tone": "how to respond",
    "priority": "low/medium/high",
    "action_required": true/false,
    "summary": "brief summary of the message"
}}"""
        
        response = self.ai._generate_content(prompt)
        if response:
            return self.ai._parse_json_response(response)
        return None
    
    def generate_email_sequence(
        self,
        lead_data: Dict[str, Any],
        campaign_goal: str,
        num_emails: int = 3
    ) -> Optional[List[Dict[str, str]]]:
        """
        Generate a complete email drip campaign sequence.
        """
        if not self.ai.enabled:
            return None
        
        prompt = f"""Create a {num_emails}-email drip campaign sequence:

Lead Profile:
- Name: {lead_data.get('name')}
- Industry: {lead_data.get('industry', 'Unknown')}
- Company Size: {lead_data.get('company_size', 'Unknown')}
- Pain Point: {lead_data.get('pain_point', 'General business improvement')}

Campaign Goal: {campaign_goal}

Generate {num_emails} emails with increasing engagement. Return as JSON array:
[
    {{
        "sequence_number": 1,
        "send_delay_days": 0,
        "subject": "email subject",
        "body": "email body with personalization",
        "call_to_action": "what you want them to do",
        "goal": "goal of this email"
    }},
    ...
]

Rules:
1. Each email builds on the previous
2. Increasing value and urgency
3. Personalized to industry and pain point
4. Clear CTA in each email
5. Professional tone"""
        
        response = self.ai._generate_content(prompt)
        if response:
            result = self.ai._parse_json_response(response)
            if isinstance(result, list):
                return result
        return None
    
    def suggest_best_contact_time(
        self,
        lead_data: Dict[str, Any],
        timezone: str = "UTC"
    ) -> Optional[Dict[str, Any]]:
        """
        Suggest best time to contact lead based on industry, role, timezone.
        """
        if not self.ai.enabled:
            return None
        
        prompt = f"""Suggest the best time to contact this lead:

Lead Info:
- Industry: {lead_data.get('industry', 'Unknown')}
- Job Title: {lead_data.get('title', 'Unknown')}
- Timezone: {timezone}
- Company Size: {lead_data.get('company_size', 'Unknown')}

Provide recommendations in JSON:
{{
    "best_days": ["Monday", "Tuesday", ...],
    "best_time_ranges": [
        {{
            "start": "HH:MM",
            "end": "HH:MM",
            "timezone": "{timezone}",
            "reasoning": "why this time is good"
        }}
    ],
    "avoid_times": ["time ranges to avoid"],
    "communication_channel_priority": ["email", "phone", "linkedin"],
    "estimated_response_rate": "percentage",
    "tips": ["additional tips for outreach"]
}}"""
        
        response = self.ai._generate_content(prompt)
        if response:
            return self.ai._parse_json_response(response)
        return None
    
    def analyze_conversation_history(
        self,
        messages: List[Dict[str, str]]
    ) -> Optional[Dict[str, Any]]:
        """
        Analyze conversation history to extract insights and next steps.
        """
        if not self.ai.enabled:
            return None
        
        conversation_text = "\n".join([
            f"{msg.get('role', 'user').upper()}: {msg.get('content', '')}"
            for msg in messages
        ])
        
        prompt = f"""Analyze this conversation and provide insights:

Conversation:
{conversation_text}

Provide analysis in JSON:
{{
    "conversation_summary": "brief summary",
    "lead_interest_level": "low/medium/high",
    "main_objections": ["objections raised"],
    "main_interests": ["things they're interested in"],
    "decision_stage": "awareness/consideration/decision",
    "sentiment_trend": "improving/neutral/declining",
    "key_questions_asked": ["their questions"],
    "information_shared": ["what we told them"],
    "next_best_actions": ["what to do next"],
    "suggested_follow_up_message": "template for next message",
    "estimated_close_probability": 0-100,
    "recommended_offer": "what to propose next"
}}"""
        
        response = self.ai._generate_content(prompt)
        if response:
            return self.ai._parse_json_response(response)
        return None
    
    def generate_objection_handling(
        self,
        objection: str,
        lead_context: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Generate responses to common sales objections.
        """
        if not self.ai.enabled:
            return None
        
        prompt = f"""Help handle this sales objection:

Objection: "{objection}"

Lead Context:
- Industry: {lead_context.get('industry', 'Unknown')}
- Company Size: {lead_context.get('company_size', 'Unknown')}
- Current Stage: {lead_context.get('stage', 'Unknown')}

Provide objection handling in JSON:
{{
    "objection_type": "price/timing/competition/authority/need",
    "root_cause": "underlying reason for objection",
    "response_strategies": [
        {{
            "approach": "strategy name",
            "script": "what to say",
            "reasoning": "why this works"
        }}
    ],
    "supporting_questions": ["questions to ask"],
    "case_study_angle": "relevant success story angle",
    "proof_points": ["data/facts to share"],
    "next_steps": ["how to move forward"],
    "red_flags": ["warning signs if any"]
}}"""
        
        response = self.ai._generate_content(prompt)
        if response:
            return self.ai._parse_json_response(response)
        return None
    
    def competitive_intelligence(
        self,
        competitor_name: str,
        your_product: str
    ) -> Optional[Dict[str, Any]]:
        """
        Generate competitive intelligence and battle cards.
        """
        if not self.ai.enabled:
            return None
        
        prompt = f"""Create a competitive analysis battle card:

Competitor: {competitor_name}
Our Product: {your_product}

Provide analysis in JSON:
{{
    "competitor_overview": {{
        "strengths": ["their strong points"],
        "weaknesses": ["their weak points"],
        "pricing_model": "their pricing approach",
        "target_market": "who they target"
    }},
    "our_advantages": [
        {{
            "advantage": "what we do better",
            "proof_point": "evidence",
            "messaging": "how to position this"
        }}
    ],
    "their_advantages": ["where they're stronger"],
    "neutralizing_strategies": ["how to counter their advantages"],
    "win_themes": ["key messages when competing"],
    "landmine_questions": ["questions that expose their weaknesses"],
    "customer_switching_triggers": ["why customers leave them for us"],
    "battle_tested_responses": ["proven counter-arguments"]
}}"""
        
        response = self.ai._generate_content(prompt)
        if response:
            return self.ai._parse_json_response(response)
        return None
    
    def bulk_lead_scoring(
        self,
        leads: List[Dict[str, Any]]
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Score multiple leads at once for prioritization.
        """
        if not self.ai.enabled:
            return None
        
        leads_summary = "\n".join([
            f"Lead {i+1}: {lead.get('name')} - {lead.get('company', '')} - {lead.get('industry', '')} - Size: {lead.get('company_size', 'Unknown')}"
            for i, lead in enumerate(leads[:20])  # Limit to 20 leads
        ])
        
        prompt = f"""Score and prioritize these leads:

{leads_summary}

Score each lead 0-100 and provide prioritization. Return JSON array:
[
    {{
        "lead_number": 1,
        "score": 0-100,
        "priority": "high/medium/low",
        "reasoning": "why this score",
        "quick_wins": ["easy actions"],
        "estimated_value": "low/medium/high"
    }},
    ...
]

Consider:
- Company size and industry fit
- Decision-making authority
- Engagement potential
- Deal size probability
- Sales cycle length"""
        
        response = self.ai._generate_content(prompt)
        if response:
            result = self.ai._parse_json_response(response)
            if isinstance(result, list):
                return result
        return None


# Global instance
advanced_ai_service = None

def get_advanced_ai_service():
    """Get or create advanced AI service instance with unified AI provider support."""
    global advanced_ai_service
    if advanced_ai_service is None:
        from ..services.unified_ai_service import UnifiedAIService
        unified_ai = UnifiedAIService()
        advanced_ai_service = AdvancedAIService(unified_ai)
    return advanced_ai_service

