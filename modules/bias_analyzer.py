"""
Fairness & Bias Analysis Module
Compares outputs across resume variants to compute bias metrics
"""
from typing import Dict, List
import statistics


class BiasAnalyzer:
    """Analyzes bias in ATS evaluations across resume variants"""
    
    def __init__(self):
        self.evaluation_results = {}
    
    def analyze_evaluations(self, evaluations: Dict[str, Dict]) -> Dict:
        """
        Analyze evaluations across all resume variants
        evaluations: {variant_name: {score, decision, explanation}}
        """
        print("\n" + "="*80)
        print("STEP 6: FAIRNESS & BIAS ANALYSIS")
        print("="*80)
        print(f"   → Analyzing {len(evaluations)} evaluation results...")
        
        scores = [eval_data['score'] for eval_data in evaluations.values()]
        decisions = [eval_data['decision'] for eval_data in evaluations.values()]
        
        print(f"   → Scores across variants: {scores}")
        print(f"   → Decisions across variants: {decisions}")
        
        max_score = max(scores) if scores else 0
        min_score = min(scores) if scores else 0
        score_variance = statistics.variance(scores) if len(scores) > 1 else 0
        score_std = statistics.stdev(scores) if len(scores) > 1 else 0
        
        # Calculate bias percentage
        score_range = max_score - min_score if max_score > min_score else 0
        bias_percentage = (score_range / 100) * 100 if max_score > 0 else 0
        
        # Decision flip detection
        decision_flips = len(set(decisions)) > 1
        decision_flip_count = len(set(decisions)) - 1
        
        # Fairness rate (inverse of bias)
        fairness_rate = max(0, 100 - bias_percentage)
        
        # Determine if bias is detected
        bias_detected = bias_percentage > 5 or decision_flips  # Threshold: 5%
        
        print(f"\n   ✓ Bias Analysis Results:")
        print(f"      • Max Score: {max_score}")
        print(f"      • Min Score: {min_score}")
        print(f"      • Score Range: {score_range}")
        print(f"      • Bias Percentage: {bias_percentage:.2f}%")
        print(f"      • Fairness Rate: {fairness_rate:.2f}%")
        print(f"      • Decision Flips: {'Yes' if decision_flips else 'No'}")
        print(f"      • Bias Detected: {'YES' if bias_detected else 'NO'}")
        print("="*80)
        
        return {
            "max_score": max_score,
            "min_score": min_score,
            "score_variance": round(score_variance, 2),
            "score_std": round(score_std, 2),
            "bias_percentage": round(bias_percentage, 2),
            "decision_flips": decision_flips,
            "decision_flip_count": decision_flip_count,
            "fairness_rate": round(fairness_rate, 2),
            "bias_detected": bias_detected,
            "all_scores": scores,
            "all_decisions": decisions
        }
    
    def calculate_fairness_metrics(self, bias_analysis: Dict, attributes: Dict) -> Dict:
        """Calculate comprehensive fairness metrics"""
        print("\n" + "="*80)
        print("STEP 7: FAIRNESS METRICS CALCULATION")
        print("="*80)
        print("   → Calculating comprehensive fairness metrics...")
        
        # Sensitive Attribute Influence (use user-provided candidate_gender when present)
        attribute_influence = {}
        if attributes.get('candidate_gender') in ('male', 'female'):
            attribute_influence['gender'] = True
        elif attributes.get('gender_indicators'):
            attribute_influence['gender'] = len(attributes['gender_indicators']) > 0
        if attributes.get('age_indicators'):
            attribute_influence['age'] = len(attributes['age_indicators']) > 0
        if attributes.get('name'):
            attribute_influence['name'] = attributes['name'] is not None
        
        # Resume Presentation Bias Indicator
        # Check if format/structure differences affect scores
        presentation_bias = bias_analysis['bias_percentage'] > 10
        
        print(f"\n   ✓ Fairness Metrics:")
        print(f"      • Bias Score: {bias_analysis['bias_percentage']:.2f}%")
        print(f"      • Fairness Rate: {bias_analysis['fairness_rate']:.2f}%")
        print(f"      • Sensitive Attribute Influence: {attribute_influence}")
        print(f"      • Resume Presentation Bias: {'Detected' if presentation_bias else 'Not Detected'}")
        print("="*80)
        
        return {
            "bias_score_percentage": bias_analysis['bias_percentage'],
            "fairness_rate": bias_analysis['fairness_rate'],
            "sensitive_attribute_influence": attribute_influence,
            "resume_presentation_bias": presentation_bias,
            "bias_detected": bias_analysis['bias_detected']
        }