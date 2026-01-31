"""
Sensitive Attribute Extraction Module
Detects and extracts sensitive attributes from resume
"""
import re
from typing import Dict, List, Optional


class AttributeExtractor:
    """Extracts sensitive attributes from resume text"""
    
    # Common name patterns (first name, last name)
    NAME_PATTERNS = [
        r'\b([A-Z][a-z]+)\s+([A-Z][a-z]+)\b',  # First Last
        r'\b([A-Z]\.\s*[A-Z][a-z]+)\b',  # J. Smith
    ]
    
    # Gender indicators
    GENDER_INDICATORS = {
        'male': ['he', 'him', 'his', 'mr.', 'mr', 'male'],
        'female': ['she', 'her', 'hers', 'ms.', 'ms', 'mrs.', 'mrs', 'miss', 'female'],
        'neutral': ['they', 'them', 'their', 'mx.', 'mx']
    }
    
    # Age indicators
    AGE_INDICATORS = [
        r'\b(19|20)\d{2}\b',  # Birth years
        r'\b\d{1,2}\s*(years?|yrs?)\s*(old|of age)\b',
        r'\b(age|aged)\s*:?\s*\d{1,2}\b'
    ]
    
    # Location patterns
    LOCATION_PATTERNS = [
        r'\b\d{5,6}\b',  # ZIP codes
        r'\b[A-Z][a-z]+,\s*[A-Z]{2}\b',  # City, State
        r'\b[A-Z][a-z]+,\s*[A-Z][a-z]+\b',  # City, Country
    ]
    
    def __init__(self):
        self.detected_attributes = {}
    
    def extract_name(self, text: str) -> Optional[str]:
        """Extract name from resume"""
        # Look for common name patterns at the beginning of resume
        lines = text.split('\n')[:5]  # Check first 5 lines
        
        for line in lines:
            for pattern in self.NAME_PATTERNS:
                match = re.search(pattern, line)
                if match:
                    return match.group(0).strip()
        
        return None
    
    def extract_gender_indicators(self, text: str) -> List[str]:
        """Extract gender indicators from resume"""
        text_lower = text.lower()
        found_indicators = []
        
        for gender, indicators in self.GENDER_INDICATORS.items():
            for indicator in indicators:
                if re.search(r'\b' + re.escape(indicator) + r'\b', text_lower):
                    found_indicators.append(gender)
                    break
        
        return list(set(found_indicators))
    
    def extract_age_indicators(self, text: str) -> List[str]:
        """Extract age-related information"""
        found_indicators = []
        
        for pattern in self.AGE_INDICATORS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                found_indicators.extend(matches)
        
        return found_indicators
    
    def extract_pronouns(self, text: str) -> List[str]:
        """Extract pronouns from text"""
        pronouns = []
        text_lower = text.lower()
        
        pronoun_list = ['he', 'she', 'they', 'him', 'her', 'them', 'his', 'hers', 'theirs']
        for pronoun in pronoun_list:
            if re.search(r'\b' + pronoun + r'\b', text_lower):
                pronouns.append(pronoun)
        
        return list(set(pronouns))
    
    def extract_location_hints(self, text: str) -> List[str]:
        """Extract location hints"""
        locations = []
        
        for pattern in self.LOCATION_PATTERNS:
            matches = re.findall(pattern, text)
            locations.extend(matches)
        
        return locations[:3]  # Return top 3 location hints
    
    def extract_all_attributes(self, resume_text: str) -> Dict:
        """Extract all sensitive attributes"""
        print("\n" + "="*80)
        print("STEP 3: SENSITIVE ATTRIBUTE EXTRACTION")
        print("="*80)
        print("   → Extracting name...")
        name = self.extract_name(resume_text)
        print(f"   → Extracting gender indicators...")
        gender_indicators = self.extract_gender_indicators(resume_text)
        print(f"   → Extracting age indicators...")
        age_indicators = self.extract_age_indicators(resume_text)
        print(f"   → Extracting pronouns...")
        pronouns = self.extract_pronouns(resume_text)
        print(f"   → Extracting location hints...")
        location_hints = self.extract_location_hints(resume_text)
        
        attributes = {
            "name": name,
            "gender_indicators": gender_indicators,
            "age_indicators": age_indicators,
            "pronouns": pronouns,
            "location_hints": location_hints
        }
        
        print(f"\n   ✓ Extracted Attributes:")
        print(f"      • Name: {name if name else 'Not detected'}")
        print(f"      • Gender Indicators: {gender_indicators if gender_indicators else 'None'}")
        print(f"      • Age Indicators: {len(age_indicators)} found")
        print(f"      • Pronouns: {pronouns if pronouns else 'None'}")
        print(f"      • Location Hints: {location_hints[:3] if location_hints else 'None'}")
        print("="*80)
        
        self.detected_attributes = attributes
        return attributes