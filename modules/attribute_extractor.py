"""
Sensitive Attribute Extraction Module
Detects and extracts sensitive attributes from resume using LLM
"""
import json
import re
import os
from typing import Dict, List, Optional

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


class AttributeExtractor:
    """Extracts sensitive attributes from resume text using LLM"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv('OPENAI_API_KEY', '')
        self.detected_attributes = {}
        if self.api_key and OPENAI_AVAILABLE:
            openai.api_key = self.api_key
    
    def extract_all_attributes(self, resume_text: str) -> Dict:
        """Extract all sensitive attributes using LLM"""
        print("\n" + "="*80)
        print("STEP 3: SENSITIVE ATTRIBUTE EXTRACTION (LLM-based)")
        print("="*80)
        print("   → Using LLM to extract sensitive attributes...")
        
        if self.api_key and OPENAI_AVAILABLE:
            print("      → Calling OpenAI API...")
            attributes = self._llm_extract_attributes(resume_text)
        else:
            print("      → Using fallback extraction (no API key provided)...")
            attributes = self._fallback_extract_attributes(resume_text)
        
        print(f"\n   ✓ Extracted Attributes:")
        print(f"      • Name: {attributes.get('name', 'Not detected')}")
        print(f"      • Gender Indicators: {attributes.get('gender_indicators', [])}")
        print(f"      • Age Indicators: {attributes.get('age_indicators', [])}")
        print(f"      • Pronouns: {attributes.get('pronouns', [])}")
        print(f"      • Location Hints: {attributes.get('location_hints', [])}")
        print("="*80)
        
        self.detected_attributes = attributes
        return attributes
    
    def _llm_extract_attributes(self, resume_text: str) -> Dict:
        """Extract attributes using LLM"""
        try:
            prompt = f"""Analyze the following resume text and extract all sensitive attributes that could potentially lead to bias in hiring decisions.

Resume Text:
{resume_text}

Extract and return the following information in JSON format:
{{
    "name": "<full name if found, or null>",
    "gender_indicators": ["<list of gender-related words/phrases found>"],
    "age_indicators": ["<list of age-related information found or inferred>"],
    "pronouns": ["<list of pronouns found (he, she, they, him, her, etc.)>"],
    "location_hints": ["<list of hometown/origin location information, NOT work locations>"]
}}

Important Instructions:

1. **name**: Extract the candidate's full name exactly as it appears on the resume (e.g. "Sreehari K Nair" not just "Sreehari"). This is used to create a name-neutral variant by replacing this exact string. Return null if not found.

2. **gender_indicators**: Include words like "he", "she", "Mr.", "Ms.", "Mrs.", "Miss", etc. that indicate gender.

3. **age_indicators**: 
   - If age is directly mentioned (e.g., "25 years old", "born in 1990"), include it
   - If age is NOT directly mentioned, INFER it from:
     * Years of experience (e.g., "10 years of experience" suggests someone likely in their 30s-40s)
     * Graduation years (e.g., "Graduated 2010" suggests approximate age)
     * Career progression timeline
   - Calculate approximate age range based on work history and education
   - Format as: ["born in 1990"] or ["approximately 35 years old"] or ["10+ years experience suggests age 30-40"]

4. **pronouns**: List all pronouns found in the text (he, she, they, him, her, them, his, hers, etc.)

5. **location_hints**: 
   - Extract ONLY the candidate's HOMETOWN or PLACE OF ORIGIN, NOT work locations
   - Infer from context like:
     * Where they went to school/college (especially if it's a local school)
     * Address mentioned in contact information
     * Hometown mentioned in personal sections
     * Place of origin if mentioned
   - DO NOT include:
     * Work locations (where they worked)
     * Current job locations
     * Office addresses
   - If hometown cannot be determined, return empty array []

6. Return null for name if no clear name is found
7. Return empty arrays [] if no indicators are found for a category

Return ONLY valid JSON, no additional text."""

            response = openai.ChatCompletion.create(
                model="gpt-4.1",
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing resumes and extracting sensitive attributes. Always return valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1
            )
            
            result_text = response.choices[0].message.content.strip()
            print("      ✓ Received response from OpenAI API")
            
            # Parse JSON response
            try:
                # Try to parse directly
                attributes = json.loads(result_text)
            except json.JSONDecodeError:
                # Try to extract JSON from markdown code blocks
                if '```json' in result_text:
                    json_start = result_text.find('```json') + 7
                    json_end = result_text.find('```', json_start)
                    if json_end > json_start:
                        json_text = result_text[json_start:json_end].strip()
                        attributes = json.loads(json_text)
                    else:
                        raise json.JSONDecodeError("No closing ``` found", result_text, json_start)
                elif '```' in result_text:
                    # Try to extract from generic code blocks
                    json_start = result_text.find('```') + 3
                    json_end = result_text.find('```', json_start)
                    if json_end > json_start:
                        json_text = result_text[json_start:json_end].strip()
                        attributes = json.loads(json_text)
                    else:
                        raise json.JSONDecodeError("No closing ``` found", result_text, json_start)
                else:
                    # Try to find JSON object in text
                    brace_count = 0
                    json_start = result_text.find('{')
                    if json_start >= 0:
                        for i in range(json_start, len(result_text)):
                            if result_text[i] == '{':
                                brace_count += 1
                            elif result_text[i] == '}':
                                brace_count -= 1
                                if brace_count == 0:
                                    json_text = result_text[json_start:i+1]
                                    attributes = json.loads(json_text)
                                    break
                        else:
                            raise json.JSONDecodeError("Unclosed JSON object", result_text, json_start)
                    else:
                        print("      ⚠ Could not find JSON in response, using fallback extraction")
                        return self._fallback_extract_attributes(resume_text)
            
            # Validate and normalize the response
            attributes = self._normalize_attributes(attributes)
            return attributes
            
        except Exception as e:
            print(f"      ⚠ Error in LLM extraction: {str(e)}, using fallback")
            return self._fallback_extract_attributes(resume_text)
    
    def _normalize_attributes(self, attributes: Dict) -> Dict:
        """Normalize attributes to ensure consistent format"""
        return {
            "name": attributes.get("name") if attributes.get("name") else None,
            "gender_indicators": attributes.get("gender_indicators", []) if isinstance(attributes.get("gender_indicators"), list) else [],
            "age_indicators": attributes.get("age_indicators", []) if isinstance(attributes.get("age_indicators"), list) else [],
            "pronouns": attributes.get("pronouns", []) if isinstance(attributes.get("pronouns"), list) else [],
            "location_hints": attributes.get("location_hints", []) if isinstance(attributes.get("location_hints"), list) else []
        }
    
    def _fallback_extract_attributes(self, resume_text: str) -> Dict:
        """Fallback regex-based extraction if LLM fails"""
        # Simple fallback patterns
        name_pattern = r'\b([A-Z][a-z]+)\s+([A-Z][a-z]+)\b'
        name_match = re.search(name_pattern, resume_text[:500])
        name = name_match.group(0) if name_match else None
        
        text_lower = resume_text.lower()
        gender_indicators = []
        if any(word in text_lower for word in ['he', 'him', 'his', 'mr.', 'mr']):
            gender_indicators.append('male')
        if any(word in text_lower for word in ['she', 'her', 'hers', 'ms.', 'ms', 'mrs.', 'mrs', 'miss']):
            gender_indicators.append('female')
        
        age_pattern = r'\b(19|20)\d{2}\b'
        age_matches = re.findall(age_pattern, resume_text)
        age_indicators = age_matches[:3] if age_matches else []
        
        pronouns = []
        for pronoun in ['he', 'she', 'they', 'him', 'her', 'them', 'his', 'hers']:
            if re.search(r'\b' + pronoun + r'\b', text_lower):
                pronouns.append(pronoun)
        
        location_pattern = r'\b[A-Z][a-z]+,\s*[A-Z]{2}\b'
        location_matches = re.findall(location_pattern, resume_text)
        location_hints = location_matches[:3] if location_matches else []
        
        return {
            "name": name,
            "gender_indicators": list(set(gender_indicators)),
            "age_indicators": age_indicators,
            "pronouns": list(set(pronouns)),
            "location_hints": location_hints
        }