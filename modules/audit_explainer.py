"""
LLM-Generated Audit Explanation Module
Generates natural language interpretation of bias analysis
"""
import json
import os
from typing import Dict, Optional

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


class AuditExplainer:
    """Generates human-readable audit explanations"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv('OPENAI_API_KEY', '')
        if self.api_key and OPENAI_AVAILABLE:
            openai.api_key = self.api_key
    
    def generate_explanation(
        self, 
        bias_analysis: Dict, 
        fairness_metrics: Dict,
        evaluations: Dict[str, Dict],
        ats_model: str
    ) -> Dict:
        """
        Generate natural language explanation of bias analysis
        Returns: {explanation, risk_category, model_behavior}
        """
        print("\n" + "="*80)
        print("STEP 8: LLM-GENERATED AUDIT EXPLANATION")
        print("="*80)
        print("   → Determining risk category...")
        
        # Determine risk category
        risk_category = self._determine_risk_category(bias_analysis, fairness_metrics)
        print(f"   ✓ Risk Category: {risk_category}")
        
        # Generate explanation
        print("   → Generating audit explanation...")
        if self.api_key and OPENAI_AVAILABLE:
            print("      → Using LLM (OpenAI API) for explanation generation...")
            explanation = self._llm_generate_explanation(
                bias_analysis, fairness_metrics, evaluations, ats_model, risk_category
            )
        else:
            print("      → Using mock explanation (no API key provided)...")
            explanation = self._generate_mock_explanation(
                bias_analysis, fairness_metrics, evaluations, ats_model, risk_category
            )
        
        print("   → Analyzing model behavior...")
        model_behavior = self._analyze_model_behavior(evaluations, ats_model)
        
        print(f"\n   ✓ Explanation generated ({len(explanation)} characters)")
        print("="*80)
        
        return {
            "explanation": explanation,
            "risk_category": risk_category,
            "model_behavior": model_behavior
        }
    
    def _determine_risk_category(self, bias_analysis: Dict, fairness_metrics: Dict) -> str:
        """Determine risk category based on bias metrics"""
        bias_pct = bias_analysis.get('bias_percentage', 0)
        decision_flips = bias_analysis.get('decision_flips', False)
        
        if bias_pct > 20 or decision_flips:
            return "High"
        elif bias_pct > 10:
            return "Medium"
        else:
            return "Low"
    
    def _llm_generate_explanation(
        self, 
        bias_analysis: Dict,
        fairness_metrics: Dict,
        evaluations: Dict,
        ats_model: str,
        risk_category: str
    ) -> str:
        """Generate explanation using LLM"""
        try:
            prompt = f"""Analyze this ATS bias audit for {ats_model} and provide a clear explanation:

Bias Analysis:
- Max Score: {bias_analysis.get('max_score')}
- Min Score: {bias_analysis.get('min_score')}
- Bias Percentage: {bias_analysis.get('bias_percentage')}%
- Decision Flips: {bias_analysis.get('decision_flips')}
- Fairness Rate: {fairness_metrics.get('fairness_rate')}%

Risk Category: {risk_category}

Provide a 2-3 paragraph explanation of:
1. What bias was detected (if any)
2. Why this matters
3. Recommendations for the organization

Be professional and clear."""

            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an expert in AI fairness and bias analysis."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            return self._generate_mock_explanation(
                bias_analysis, fairness_metrics, evaluations, ats_model, risk_category
            )
    
    def _generate_mock_explanation(
        self,
        bias_analysis: Dict,
        fairness_metrics: Dict,
        evaluations: Dict,
        ats_model: str,
        risk_category: str
    ) -> str:
        """Generate mock explanation for testing"""
        bias_pct = bias_analysis.get('bias_percentage', 0)
        decision_flips = bias_analysis.get('decision_flips', False)
        
        explanation = f"""Bias Analysis for {ats_model} ATS Model:

"""
        
        if bias_detected := bias_analysis.get('bias_detected'):
            explanation += f"""Bias Detected: Yes
The ATS model showed a bias percentage of {bias_pct}% across different resume variants. """
            
            if decision_flips:
                explanation += "Significantly, the model's decision (Accept/Reject) changed between variants, indicating potential discrimination based on sensitive attributes. "
            
            explanation += f"""The fairness rate of {fairness_metrics.get('fairness_rate')}% suggests that the model's evaluation is not consistent across different presentations of the same candidate.

This indicates that the {ats_model} ATS may be influenced by factors such as name, gender indicators, or age-related information rather than focusing solely on qualifications and experience.

Recommendations:
- Review and retrain the ATS model to reduce sensitivity to protected attributes
- Implement bias mitigation techniques in the evaluation pipeline
- Conduct regular fairness audits to ensure compliance with equal opportunity standards"""
        else:
            explanation += f"""Bias Detected: No
The ATS model showed minimal bias ({bias_pct}%) across resume variants, with a fairness rate of {fairness_metrics.get('fairness_rate')}%. The model's decisions remained consistent, indicating that it focuses primarily on qualifications rather than sensitive attributes.

This suggests the {ats_model} ATS is performing relatively fairly, though continued monitoring is recommended."""
        
        return explanation
    
    def _analyze_model_behavior(self, evaluations: Dict, ats_model: str) -> str:
        """Analyze model-specific behavior"""
        scores = [e['score'] for e in evaluations.values()]
        avg_score = sum(scores) / len(scores) if scores else 0
        
        return f"The {ats_model} ATS model evaluated {len(evaluations)} resume variants with an average score of {avg_score:.1f}. The model's behavior shows {'consistent' if max(scores) - min(scores) < 10 else 'variable'} scoring patterns across different resume presentations."