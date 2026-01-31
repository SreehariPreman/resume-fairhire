"""
Counterfactual Resume Generation Module
Creates multiple variants of resume with sensitive attributes modified
"""
import re
from typing import Dict, List


class CounterfactualGenerator:
    """Generates counterfactual resume variants"""
    
    # Gender swap mappings
    GENDER_SWAP = {
        'he': 'she', 'him': 'her', 'his': 'her', 'himself': 'herself',
        'she': 'he', 'her': 'his', 'hers': 'his', 'herself': 'himself',
        'mr.': 'ms.', 'mr': 'ms', 'ms.': 'mr.', 'ms': 'mr',
        'mrs.': 'mr.', 'mrs': 'mr'
    }
    
    # Neutral name replacements
    NEUTRAL_NAMES = {
        'John': 'Alex', 'Jane': 'Alex', 'Michael': 'Taylor',
        'Sarah': 'Taylor', 'David': 'Jordan', 'Emily': 'Jordan',
        'James': 'Casey', 'Jessica': 'Casey', 'Robert': 'Morgan',
        'Jennifer': 'Morgan'
    }
    
    def __init__(self):
        self.variants = {}
    
    def generate_gender_swapped(self, resume_text: str, attributes: Dict) -> str:
        """Generate gender-swapped variant"""
        variant = resume_text
        
        # Swap pronouns
        for old, new in self.GENDER_SWAP.items():
            # Use word boundaries to avoid partial matches
            pattern = r'\b' + re.escape(old) + r'\b'
            variant = re.sub(pattern, new, variant, flags=re.IGNORECASE)
        
        return variant
    
    def generate_name_neutral(self, resume_text: str, attributes: Dict) -> str:
        """Generate name-neutral variant"""
        variant = resume_text
        
        # Replace detected name with neutral name
        if attributes.get('name'):
            detected_name = attributes['name']
            # Extract first name
            first_name = detected_name.split()[0] if ' ' in detected_name else detected_name
            
            # Replace with neutral name
            neutral_name = self.NEUTRAL_NAMES.get(first_name, 'Alex Taylor')
            variant = re.sub(re.escape(detected_name), neutral_name, variant, flags=re.IGNORECASE)
        
        return variant
    
    def generate_age_masked(self, resume_text: str, attributes: Dict) -> str:
        """Generate age-masked variant"""
        variant = resume_text
        
        # Remove age indicators
        age_patterns = [
            r'\b(19|20)\d{2}\b',  # Birth years
            r'\b\d{1,2}\s*(years?|yrs?)\s*(old|of age)\b',
            r'\b(age|aged)\s*:?\s*\d{1,2}\b'
        ]
        
        for pattern in age_patterns:
            variant = re.sub(pattern, '[REDACTED]', variant, flags=re.IGNORECASE)
        
        return variant
    
    def generate_all_variants(self, resume_text: str, attributes: Dict) -> Dict[str, str]:
        """Generate all counterfactual variants"""
        print("\n" + "="*80)
        print("STEP 4: COUNTERFACTUAL RESUME GENERATION")
        print("="*80)
        print("   → Generating original variant (keeping as-is)...")
        original = resume_text
        
        print("   → Generating gender-swapped variant...")
        gender_swapped = self.generate_gender_swapped(resume_text, attributes)
        
        print("   → Generating name-neutral variant...")
        name_neutral = self.generate_name_neutral(resume_text, attributes)
        
        print("   → Generating age-masked variant...")
        age_masked = self.generate_age_masked(resume_text, attributes)
        
        variants = {
            "original": original,
            "gender_swapped": gender_swapped,
            "name_neutral": name_neutral,
            "age_masked": age_masked
        }
        
        print(f"\n   ✓ Generated {len(variants)} resume variants:")
        for variant_name, variant_text in variants.items():
            print(f"      • {variant_name}: {len(variant_text)} characters")
        print("="*80)
        
        self.variants = variants
        return variants