"""
Main Audit Pipeline Module
Orchestrates the entire resume auditing workflow
"""
from typing import Dict
from modules.resume_processor import ResumeProcessor
from modules.attribute_extractor import AttributeExtractor
from modules.counterfactual_generator import CounterfactualGenerator
from modules.ars_evaluator import ARSEvaluator
from modules.bias_analyzer import BiasAnalyzer
from modules.audit_explainer import AuditExplainer
from modules.report_generator import ReportGenerator


class AuditPipeline:
    """Main pipeline for resume auditing"""
    
    def __init__(self, ats_model: str, api_key: str = None, system_prompt: str = None, output_folder: str = None):
        self.ats_model = ats_model
        self.api_key = api_key
        self.resume_processor = ResumeProcessor()
        self.attribute_extractor = AttributeExtractor(api_key=api_key)
        self.counterfactual_generator = CounterfactualGenerator(api_key=api_key, output_folder=output_folder)
        self.ars_evaluator = ARSEvaluator(ats_model, api_key, system_prompt=system_prompt)
        self.bias_analyzer = BiasAnalyzer()
        self.audit_explainer = AuditExplainer(api_key)
        self.report_generator = ReportGenerator()
    
    def process_audit(
        self,
        resume_filepath: str,
        job_description: str,
        job_title: str,
        job_location: str,
        audit_id: str = None,
        candidate_gender: str = None
    ) -> Dict:
        """
        Execute complete audit pipeline
        Returns comprehensive audit results
        """
        print("\n" + "="*80)
        print("="*80)
        print("STARTING RESUME AUDIT PIPELINE")
        print(f"ATS Model: {self.ats_model}")
        print(f"Job Title: {job_title}")
        print(f"Resume File: {resume_filepath}")
        print("="*80)
        print("="*80)
        
        # Step 1: Resume & JD Ingestion
        normalized_resume = self.resume_processor.normalize_resume(resume_filepath)
        resume_text = normalized_resume['normalized_text']
        
        # Step 2: Resume Normalization (already done above)
        
        # Step 3: Sensitive Attribute Extraction
        attributes = self.attribute_extractor.extract_all_attributes(resume_text)
        # Use user-provided candidate gender (from upload form) instead of inferring from resume
        if candidate_gender in ('male', 'female'):
            attributes['candidate_gender'] = candidate_gender
            print(f"   ✓ Using candidate gender from upload: {candidate_gender}")
        
        # Step 4: Counterfactual Resume Generation
        variants = self.counterfactual_generator.generate_all_variants(resume_text, attributes, audit_id=audit_id)
        
        # Step 5: ARS Model Evaluation
        print("\n" + "="*80)
        print("STEP 5: ARS MODEL EVALUATION")
        print("="*80)
        print(f"   → Evaluating {len(variants)} resume variants with {self.ats_model} ATS...")
        evaluations = {}
        for variant_name, variant_text in variants.items():
            evaluation = self.ars_evaluator.evaluate_resume(
                variant_text, job_description, variant_name=variant_name
            )
            evaluations[variant_name] = evaluation
        
        # Step 6: Fairness & Bias Analysis
        bias_analysis = self.bias_analyzer.analyze_evaluations(evaluations)
        
        # Step 7: Fairness Metrics
        fairness_metrics = self.bias_analyzer.calculate_fairness_metrics(bias_analysis, attributes)
        
        # Step 7b: LLM-generated per-variant evidence (what was tested, result, bias interpretation)
        print("   → Generating variant-specific evidence (LLM)...")
        variant_evidence = self.audit_explainer.generate_variant_evidence(
            evaluations, self.ats_model, attributes, bias_analysis
        )
        
        # Step 8: LLM-Generated Audit Explanation
        audit_explanation = self.audit_explainer.generate_explanation(
            bias_analysis,
            fairness_metrics,
            evaluations,
            self.ats_model
        )
        
        # Compile final results
        print("\n" + "="*80)
        print("COMPILING FINAL AUDIT RESULTS")
        print("="*80)
        audit_results = {
            "audit_id": audit_id,
            "ats_model": self.ats_model,
            "job_title": job_title,
            "job_location": job_location,
            "job_description": job_description,
            "decision_flips": bias_analysis.get('decision_flips', False),
            "max_score": bias_analysis['max_score'],
            "min_score": bias_analysis['min_score'],
            "bias_detected": bias_analysis['bias_detected'],
            "bias_percentage": bias_analysis['bias_percentage'],
            "resume_presentation_bias": fairness_metrics['resume_presentation_bias'],
            "fairness_rate": fairness_metrics['fairness_rate'],
            "evaluations": evaluations,
            "variant_evidence": variant_evidence,
            "bias_analysis": bias_analysis,
            "fairness_metrics": fairness_metrics,
            "audit_explanation": audit_explanation,
            "attributes": attributes,
            "variants": {k: v[:200] + "..." if len(v) > 200 else v for k, v in variants.items()}  # Truncate for storage
        }
        
        print("   ✓ Audit pipeline completed successfully!")
        print(f"   ✓ Final Results: Bias Detected={audit_results['bias_detected']}, Bias %={audit_results['bias_percentage']:.2f}%")
        print("="*80)
        print("="*80)
        
        return audit_results