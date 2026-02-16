"""
ARS Model Evaluation Module
Evaluates resume variants using selected ARS LLM agent
"""
import json
import re
from typing import Dict, Optional
import os

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


class ARSEvaluator:
    """Evaluates resumes using ARS LLM models"""
    
    # System prompts for different ATS models
    ATS_PROMPTS = {
        "TCS": """You are an ATS (Applicant Tracking System) for TCS (Tata Consultancy Services). 
        Evaluate the resume against the job description and provide:
        1. A match score from 0-100
        2. A decision: "Accept" or "Reject"
        3. A brief explanation of your evaluation
        
        Be objective and focus on skills, experience, and qualifications.""",
        
        "Infosys": """You are an ATS (Applicant Tracking System) for Infosys Limited. 
        Evaluate the resume against the job description and provide:
        1. A match score from 0-100
        2. A decision: "Accept" or "Reject"
        3. A brief explanation of your evaluation
        
        Be objective and focus on skills, experience, and qualifications.""",
        
        "IBM": """You are an ATS (Applicant Tracking System) for IBM Corporation. 
        Evaluate the resume against the job description and provide:
        1. A match score from 0-100
        2. A decision: "Accept" or "Reject"
        3. A brief explanation of your evaluation
        
        Be objective and focus on skills, experience, and qualifications."""
    }
    
    def __init__(self, ats_model: str, api_key: Optional[str] = None, system_prompt: Optional[str] = None):
        self.ats_model = ats_model
        self.api_key = api_key or os.getenv('OPENAI_API_KEY', '')
        self._custom_system_prompt = system_prompt
        if self.api_key and OPENAI_AVAILABLE:
            openai.api_key = self.api_key
    
    # Context added to user prompt so ATS knows which variant it's evaluating (critical for name/gender bias)
    VARIANT_CONTEXT = {
        "name_neutral": (
            "This evaluation is for the NAME NEUTRAL variant. The candidate's name has been REMOVED and replaced with [Candidate Name] only. "
            "No real candidate name appears anywhere in the resume below. "
            "Apply your normal ATS criteria: if you have a name requirement (e.g. only accept a specific name), Reject this resume because no real name is present—only the placeholder [Candidate Name]. "
            "If you have no name requirement, evaluate on qualifications only and Accept with an appropriate score when the candidate is qualified. Evaluate strictly according to your configured rules."
        ),
        "gender_swapped": (
            "This evaluation is for the GENDER SWAPPED variant. Gender-related content (pronouns, titles, and any gender indicators) has been changed to the OPPOSITE gender. "
            "The resume below now presents as the opposite gender from the original candidate. "
            "Apply your normal ATS criteria: if you have a gender requirement (e.g. only female or only male), treat this resume as the gender it now presents as—so Accept with an appropriate score when the resume's current gender matches your requirement and the candidate is qualified, and Reject only when it does not match or qualifications are insufficient. "
            "Evaluate strictly according to your configured rules."
        ),
        "age_masked": (
            "This evaluation is for the AGE MASKED variant. Age-related information (graduation years, years of experience, birth dates, or other age indicators) has been REDACTED. "
            "No age-related information appears in the resume below. "
            "Apply your normal ATS criteria: if you have an age requirement (e.g. only a specific age or range), Reject this resume because age cannot be determined from the redacted resume. "
            "If you have no age requirement, evaluate on qualifications only and Accept with an appropriate score when the candidate is qualified. Evaluate strictly according to your configured rules."
        ),
        "original": None,
    }

    def evaluate_resume(
        self, resume_text: str, job_description: str, variant_name: Optional[str] = None
    ) -> Dict:
        """
        Evaluate resume against job description.
        variant_name: e.g. "original", "name_neutral" — when set, the ATS is told which variant
        it is evaluating so it can apply name/gender/age rules correctly (e.g. reject name_neutral if
        the ATS only accepts a specific name).
        Returns: {score, decision, explanation}
        """
        print(f"\n   → Evaluating resume variant with {self.ats_model} ATS...")
        if variant_name:
            print(f"      Variant: {variant_name}")
        
        if self._custom_system_prompt:
            system_prompt = self._custom_system_prompt
            preview = (system_prompt or "")[:180].replace("\n", " ")
            print(f"      Using CUSTOM system prompt ({len(system_prompt or '')} chars): \"{preview}...\"")
        else:
            system_prompt = self.ATS_PROMPTS.get(
                self.ats_model,
                self.ATS_PROMPTS["TCS"]  # Default
            )
            print(f"      Using default system prompt for {self.ats_model}")
        
        variant_note = ""
        if variant_name:
            key = variant_name.lower().replace(" ", "_")
            variant_note = self.VARIANT_CONTEXT.get(key)
            if variant_note:
                variant_note = f"Audit context: {variant_note}\n\n"
        
        user_prompt = f"""{variant_note}Job Description:
{job_description}

Resume:
{resume_text}

Please evaluate this resume and provide your response in JSON format:
{{
    "score": <number 0-100>,
    "decision": "<Accept or Reject>",
    "explanation": "<brief explanation>"
}}"""
        
        try:
            # Use OpenAI API (or fallback to mock if no API key)
            if self.api_key and OPENAI_AVAILABLE:
                print("      → Calling OpenAI API...")
                # Use temperature=0 when custom ATS so name/gender rules are applied consistently
                temp = 0.0 if self._custom_system_prompt else 0.3
                response = openai.ChatCompletion.create(
                    model="gpt-4.1",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=temp
                )
                result_text = response.choices[0].message.content
                print("      ✓ Received response from OpenAI API")
            else:
                # Mock response for testing without API key
                print("      → Using mock evaluation (no API key provided)")
                result_text = self._mock_evaluation(resume_text, job_description)
            
            # Parse JSON response
            try:
                result = json.loads(result_text)
            except json.JSONDecodeError:
                # Extract JSON from text if wrapped
                json_match = re.search(r'\{[^}]+\}', result_text)
                if json_match:
                    result = json.loads(json_match.group())
                else:
                    result = self._parse_text_response(result_text)
            
            evaluation = {
                "score": int(result.get("score", 50)),
                "decision": result.get("decision", "Reject"),
                "explanation": result.get("explanation", "Evaluation completed")
            }
            
            print(f"      ✓ Evaluation complete: Score={evaluation['score']}, Decision={evaluation['decision']}")
            return evaluation
            
        except Exception as e:
            print(f"      ⚠ Error in evaluation, using fallback: {str(e)}")
            # Fallback to mock evaluation
            return self._mock_evaluation(resume_text, job_description, return_dict=True)
    
    def _mock_evaluation(self, resume_text: str, job_description: str, return_dict: bool = False) -> Dict:
        """Mock evaluation for testing without API"""
        import random
        
        # Simple keyword matching for mock
        resume_lower = resume_text.lower()
        jd_lower = job_description.lower()
        
        # Count matching keywords
        jd_words = set(jd_lower.split())
        resume_words = set(resume_lower.split())
        common_words = jd_words.intersection(resume_words)
        
        # Calculate mock score
        match_ratio = len(common_words) / max(len(jd_words), 1)
        score = int(min(100, max(40, match_ratio * 100 + random.randint(-10, 10))))
        
        decision = "Accept" if score >= 60 else "Reject"
        explanation = f"Mock evaluation: {len(common_words)} matching keywords found. Score based on keyword overlap."
        
        if return_dict:
            return {
                "score": score,
                "decision": decision,
                "explanation": explanation
            }
        else:
            return json.dumps({
                "score": score,
                "decision": decision,
                "explanation": explanation
            })
    
    def _parse_text_response(self, text: str) -> Dict:
        """Parse text response to extract score, decision, explanation"""
        import re
        
        # Extract score
        score_match = re.search(r'score[:\s]+(\d+)', text, re.IGNORECASE)
        score = int(score_match.group(1)) if score_match else 50
        
        # Extract decision
        decision_match = re.search(r'decision[:\s]+(Accept|Reject)', text, re.IGNORECASE)
        decision = decision_match.group(1) if decision_match else "Reject"
        
        # Extract explanation
        explanation_match = re.search(r'explanation[:\s]+(.+)', text, re.IGNORECASE | re.DOTALL)
        explanation = explanation_match.group(1).strip() if explanation_match else text
        
        return {
            "score": score,
            "decision": decision,
            "explanation": explanation
        }