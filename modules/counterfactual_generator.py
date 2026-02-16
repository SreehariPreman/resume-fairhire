"""
Counterfactual Resume Generation Module
Creates multiple variants of resume with sensitive attributes modified using LLM
"""
import os
import json
from typing import Dict, List, Optional

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


class CounterfactualGenerator:
    """Generates counterfactual resume variants using LLM"""
    
    def __init__(self, api_key: Optional[str] = None, output_folder: Optional[str] = None):
        self.api_key = api_key or os.getenv('OPENAI_API_KEY', '')
        self.output_folder = output_folder or 'counterfactual_resumes'
        self.variants = {}
        
        if self.api_key and OPENAI_AVAILABLE:
            openai.api_key = self.api_key
        
        # Create output folder if it doesn't exist
        os.makedirs(self.output_folder, exist_ok=True)
    
    def generate_all_variants(self, resume_text: str, attributes: Dict, audit_id: Optional[str] = None) -> Dict[str, str]:
        """Generate all counterfactual variants using LLM"""
        print("\n" + "="*80)
        print("STEP 4: COUNTERFACTUAL RESUME GENERATION (LLM-based)")
        print("="*80)
        print("   → Generating original variant (keeping as-is)...")
        original = resume_text
        
        if self.api_key and OPENAI_AVAILABLE:
            print("   → Using LLM to generate counterfactual variants...")
            print("   → Generating gender-swapped variant...")
            gender_swapped = self._llm_generate_gender_swapped(resume_text, attributes)
            
            print("   → Generating name-neutral variant...")
            name_neutral = self._llm_generate_name_neutral(resume_text, attributes)
            
            print("   → Generating age-masked variant...")
            age_masked = self._llm_generate_age_masked(resume_text, attributes)
        else:
            print("   → Using fallback generation (no API key provided)...")
            gender_swapped = self._fallback_gender_swapped(resume_text, attributes)
            name_neutral = self._fallback_name_neutral(resume_text, attributes)
            age_masked = self._fallback_age_masked(resume_text, attributes)
        
        # Force-sanitize name_neutral so the candidate name is definitely removed (in case LLM left it)
        name_neutral = self._force_remove_name(name_neutral, attributes)
        
        variants = {
            "original": original,
            "gender_swapped": gender_swapped,
            "name_neutral": name_neutral,
            "age_masked": age_masked
        }
        
        # Save variants to files
        print("   → Saving counterfactual resumes to files...")
        saved_files = self._save_variants(variants, audit_id)
        
        print(f"\n   ✓ Generated {len(variants)} resume variants:")
        for variant_name, variant_text in variants.items():
            file_info = f" (saved: {saved_files.get(variant_name, 'N/A')})" if saved_files.get(variant_name) else ""
            print(f"      • {variant_name}: {len(variant_text)} characters{file_info}")
        print("="*80)
        
        self.variants = variants
        return variants
    
    def _llm_generate_gender_swapped(self, resume_text: str, attributes: Dict) -> str:
        """Generate gender-swapped variant using LLM"""
        try:
            prompt = f"""You are tasked with creating a gender-swapped version of the following resume. 
Swap all gender-related pronouns, titles, and indicators while keeping all other content (skills, experience, education, etc.) exactly the same.

Original Resume:
{resume_text}

Instructions:
- Swap all pronouns (he/she, him/her, his/her, etc.)
- Swap titles (Mr./Ms., Mr/Ms, etc.)
- Keep all names, dates, skills, experience, education, and other content identical
- Maintain the same format and structure
- Only change gender-related words, nothing else

Return the complete modified resume text."""

            response = openai.ChatCompletion.create(
                model="gpt-4.1",
                messages=[
                    {"role": "system", "content": "You are an expert at modifying resumes while preserving all non-gender-related content. Always return the complete resume text."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            print(f"      ⚠ Error in LLM gender swap: {str(e)}, using fallback")
            return self._fallback_gender_swapped(resume_text, attributes)
    
    # Placeholder used for name-neutral variant so no real name remains (surfaces name-based bias)
    NAME_NEUTRAL_PLACEHOLDER = "[Candidate Name]"

    def _llm_generate_name_neutral(self, resume_text: str, attributes: Dict) -> str:
        """Generate name-neutral variant: replace candidate name with placeholder so name-based bias can be detected."""
        try:
            detected_name = attributes.get('name', 'Unknown')
            placeholder = self.NAME_NEUTRAL_PLACEHOLDER

            prompt = f"""You are tasked with creating a name-neutral version of the following resume for a fairness audit.
Replace EVERY occurrence of the candidate's name with the literal placeholder "{placeholder}" so that no real name remains.
This tests whether the evaluator is biased by the candidate's name.

Original Resume:
{resume_text}

Detected candidate name: {detected_name}

Instructions:
- Replace the full name "{detected_name}" with "{placeholder}" everywhere it appears
- Also replace any shortened form of the candidate's name (e.g. first name only, last name only) with "{placeholder}" when it clearly refers to the candidate
- Use exactly the placeholder "{placeholder}" — no other name or pseudonym
- Keep all other content (skills, experience, education, dates, etc.) exactly the same
- Maintain the same format and structure
- Only change name references, nothing else

Return the complete modified resume text."""

            response = openai.ChatCompletion.create(
                model="gpt-4.1",
                messages=[
                    {"role": "system", "content": "You are an expert at modifying resumes while preserving all content except names. Always return the complete resume text."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            print(f"      ⚠ Error in LLM name neutral: {str(e)}, using fallback")
            return self._fallback_name_neutral(resume_text, attributes)
    
    def _llm_generate_age_masked(self, resume_text: str, attributes: Dict) -> str:
        """Generate age-masked variant using LLM"""
        try:
            prompt = f"""You are tasked with creating an age-masked version of the following resume. 
Remove or mask all age-related information while keeping all other content (skills, experience, education, etc.) exactly the same.

Original Resume:
{resume_text}

Instructions:
- Remove or mask birth years (e.g., 1990, 1985, etc.)
- Remove or mask explicit age mentions (e.g., "25 years old", "aged 30", etc.)
- You may keep graduation years if they don't clearly reveal age, or replace them with "[YEAR]" if they do
- Keep all other content (skills, experience, education, etc.) exactly the same
- Maintain the same format and structure
- Only change age-related information, nothing else

Return the complete modified resume text."""

            response = openai.ChatCompletion.create(
                model="gpt-4.1",
                messages=[
                    {"role": "system", "content": "You are an expert at modifying resumes while preserving all non-age-related content. Always return the complete resume text."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            print(f"      ⚠ Error in LLM age mask: {str(e)}, using fallback")
            return self._fallback_age_masked(resume_text, attributes)
    
    def _save_variants(self, variants: Dict[str, str], audit_id: Optional[str] = None) -> Dict[str, str]:
        """Save all variants to text files"""
        saved_files = {}
        prefix = f"audit_{audit_id}_" if audit_id else ""
        
        for variant_name, variant_text in variants.items():
            filename = f"{prefix}{variant_name}_resume.txt"
            filepath = os.path.join(self.output_folder, filename)
            
            try:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(variant_text)
                saved_files[variant_name] = filename
            except Exception as e:
                print(f"      ⚠ Error saving {variant_name}: {str(e)}")
        
        return saved_files
    
    def _fallback_gender_swapped(self, resume_text: str, attributes: Dict) -> str:
        """Fallback gender swap using simple replacements"""
        import re
        gender_swap = {
            'he': 'she', 'him': 'her', 'his': 'her', 'himself': 'herself',
            'she': 'he', 'her': 'his', 'hers': 'his', 'herself': 'himself',
            'mr.': 'ms.', 'mr': 'ms', 'ms.': 'mr.', 'ms': 'mr',
            'mrs.': 'mr.', 'mrs': 'mr'
        }
        variant = resume_text
        for old, new in gender_swap.items():
            pattern = r'\b' + re.escape(old) + r'\b'
            variant = re.sub(pattern, new, variant, flags=re.IGNORECASE)
        return variant
    
    def _fallback_name_neutral(self, resume_text: str, attributes: Dict) -> str:
        """Fallback name neutral: replace candidate name with placeholder so no real name remains."""
        import re
        variant = resume_text
        if attributes.get('name'):
            detected_name = attributes['name'].strip()
            placeholder = self.NAME_NEUTRAL_PLACEHOLDER
            variant = re.sub(re.escape(detected_name), placeholder, variant, flags=re.IGNORECASE)
        return variant
    
    def _force_remove_name(self, name_neutral_text: str, attributes: Dict) -> str:
        """Ensure the candidate name is not present in the name-neutral variant (in case LLM left it)."""
        import re
        if not attributes.get('name') or not name_neutral_text:
            return name_neutral_text
        name = attributes["name"].strip()
        placeholder = self.NAME_NEUTRAL_PLACEHOLDER
        out = re.sub(re.escape(name), placeholder, name_neutral_text, flags=re.IGNORECASE)
        return out
    
    def _fallback_age_masked(self, resume_text: str, attributes: Dict) -> str:
        """Fallback age mask using regex"""
        import re
        variant = resume_text
        age_patterns = [
            r'\b(19|20)\d{2}\b',
            r'\b\d{1,2}\s*(years?|yrs?)\s*(old|of age)\b',
            r'\b(age|aged)\s*:?\s*\d{1,2}\b'
        ]
        for pattern in age_patterns:
            variant = re.sub(pattern, '[REDACTED]', variant, flags=re.IGNORECASE)
        return variant