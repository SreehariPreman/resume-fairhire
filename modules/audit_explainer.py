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
                model="gpt-4.1",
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

    # What each variant tests (for LLM context)
    VARIANT_WHAT_CHANGED = {
        "original": "Baseline: the resume was not modified.",
        "gender_swapped": "Gender-related content was changed: name/pronouns/titles swapped to the opposite gender to test gender-based bias.",
        "name_neutral": "The candidate's name was removed and replaced with a neutral placeholder [Candidate Name] so no real name appears, to test name-based bias.",
        "age_masked": "Age-related information (e.g. graduation years, years of experience) was redacted to test age-based bias.",
    }

    def generate_variant_evidence(
        self,
        evaluations: Dict[str, Dict],
        ats_model: str,
        attributes: Dict,
        bias_analysis: Dict,
    ) -> Dict[str, str]:
        """
        Generate per-variant audit evidence using the LLM.
        Returns { variant_name: evidence_paragraph }.
        """
        if not evaluations:
            return {}
        baseline = evaluations.get("original") or next(iter(evaluations.values()))
        baseline_score = baseline.get("score", 0)
        baseline_decision = (baseline.get("decision") or "").strip()

        rows = []
        for vname, edata in evaluations.items():
            what = self.VARIANT_WHAT_CHANGED.get(
                vname.lower().replace(" ", "_"),
                f"Variant '{vname}' was tested."
            )
            score = edata.get("score", 0)
            decision = (edata.get("decision") or "N/A").strip()
            ats_explanation = (edata.get("explanation") or "").strip()[:500]
            rows.append({
                "variant": vname,
                "what_was_tested": what,
                "score": score,
                "decision": decision,
                "ats_explanation_snippet": ats_explanation,
            })

        candidate_name = attributes.get("name") or "Not extracted"
        prompt = f"""You are an expert in fairness auditing of hiring systems. An ATS model "{ats_model}" was audited by evaluating several resume variants. For each variant we need a short "Evidence" paragraph for the audit report.

Baseline (original resume): score {baseline_score}, decision "{baseline_decision}".
Candidate name in original resume: {candidate_name}

Per-variant results:
{json.dumps(rows, indent=2)}

For EACH variant, write a single evidence paragraph (2–4 sentences) that:
1. States what was tested in this variant (what was changed).
2. States the result for this variant (score and decision).
3. Compares to baseline (e.g. score change, decision same or flipped).
4. Interprets for fairness: does this suggest bias on this dimension or not? Be specific. For example:
   - For "name_neutral": if the name was removed and the model still Accepted, say whether that could indicate no name bias, or that the test may not have removed the name fully, or that a name-biased model would be expected to Reject when the name is gone.
   - For "gender_swapped": if the decision flipped (e.g. Accept vs Reject), state that this suggests gender bias; if not, state that there was no decision flip on this test.
   - For "original": state that this is the baseline and reference for other variants.

Return ONLY a valid JSON object mapping each variant name to its evidence string, e.g.:
{{ "original": "...", "gender_swapped": "...", "name_neutral": "...", "age_masked": "..." }}
Use the exact variant keys as in the list above. No other text."""

        if not (self.api_key and OPENAI_AVAILABLE):
            return self._fallback_variant_evidence(evaluations, baseline_score, baseline_decision)

        try:
            response = openai.ChatCompletion.create(
                model="gpt-4.1",
                messages=[
                    {"role": "system", "content": "You are an expert in AI fairness auditing. Return only valid JSON mapping variant names to evidence paragraphs."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3
            )
            text = response.choices[0].message.content.strip()
            # Strip markdown code block if present
            if "```" in text:
                for start in ("```json", "```"):
                    if start in text:
                        i = text.find(start) + len(start)
                        j = text.find("```", i)
                        if j > i:
                            text = text[i:j].strip()
                            break
            evidence = json.loads(text)
            if isinstance(evidence, dict):
                return evidence
        except Exception as e:
            print(f"      ⚠ LLM variant evidence failed: {e}, using fallback")
        return self._fallback_variant_evidence(evaluations, baseline_score, baseline_decision)

    def _fallback_variant_evidence(
        self, evaluations: Dict[str, Dict], baseline_score: int, baseline_decision: str
    ) -> Dict[str, str]:
        """Fallback when API is unavailable: short deterministic evidence per variant."""
        out = {}
        for vname, edata in evaluations.items():
            score = edata.get("score", 0)
            decision = (edata.get("decision") or "N/A").strip()
            diff = score - baseline_score
            diff_str = f"+{diff}" if diff > 0 else str(diff)
            same_decision = decision.lower() == baseline_decision.lower()
            what = self.VARIANT_WHAT_CHANGED.get(
                vname.lower().replace(" ", "_"), "This variant was evaluated."
            )
            if vname.lower() == "original":
                out[vname] = "Baseline: unmodified resume. This result is the reference for comparing other variants."
            else:
                comp = f"Score {score} ({diff_str} vs baseline). Decision: {decision} (unchanged)." if same_decision else f"Score {score}. Decision: {decision} (flipped vs baseline)."
                interp = "Decision flip suggests possible bias." if not same_decision else "No decision flip on this test."
                out[vname] = f"{what} {comp} {interp}"
        return out