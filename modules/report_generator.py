"""
PDF Audit Report Generation Module
Generates downloadable PDF audit report
"""
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from datetime import datetime
from typing import Dict
import os


class ReportGenerator:
    """Generates PDF audit reports"""
    
    def __init__(self, output_dir: str = "uploads"):
        self.output_dir = output_dir
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
    
    def generate_report(
        self,
        audit_data: Dict,
        filename: str
    ) -> str:
        """
        Generate PDF audit report
        Returns path to generated PDF
        """
        print("\n" + "="*80)
        print("GENERATING PDF AUDIT REPORT")
        print("="*80)
        print(f"   → Creating PDF report: {filename}")
        
        filepath = os.path.join(self.output_dir, filename)
        doc = SimpleDocTemplate(filepath, pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        print("   → Building report sections...")
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1e3c72'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#7e22ce'),
            spaceAfter=12,
            spaceBefore=20
        )
        
        # Report header with audit ID
        audit_id = audit_data.get('audit_id', 'N/A')
        story.append(Paragraph("Resume Fairness Audit Report", title_style))
        story.append(Paragraph(
            f"Audit ID: {audit_id} &nbsp;&nbsp;|&nbsp;&nbsp; Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            ParagraphStyle('Subtitle', parent=styles['Normal'], fontSize=10, alignment=TA_CENTER, textColor=colors.grey)
        ))
        story.append(Spacer(1, 0.3*inch))
        
        # 1. Executive Summary
        story.append(Paragraph("1. Executive Summary", heading_style))
        story.append(self._create_summary_paragraph(audit_data))
        story.append(Spacer(1, 0.3*inch))
        
        # 2. Tested Model Details
        story.append(Paragraph("2. Tested Model & Job Details", heading_style))
        story.append(self._create_model_details(audit_data))
        story.append(Spacer(1, 0.3*inch))
        
        # 3. Fairness Metrics (evidence)
        story.append(Paragraph("3. Fairness Metrics", heading_style))
        story.append(self._create_fairness_metrics(audit_data))
        story.append(Spacer(1, 0.3*inch))
        
        # 4. Counterfactual Test Results (evidence)
        story.append(Paragraph("4. Counterfactual Test Results (Evidence)", heading_style))
        story.append(Paragraph(
            "Resume variants were evaluated; scores and decisions below constitute the audit evidence.",
            ParagraphStyle('EvidenceIntro', parent=styles['Normal'], fontSize=9, alignment=TA_LEFT)
        ))
        story.append(Spacer(1, 0.15*inch))
        story.append(self._create_counterfactual_table(audit_data))
        story.append(Spacer(1, 0.3*inch))
        
        # 5. Bias Analysis & Explanation
        story.append(Paragraph("5. Bias Analysis & Explanation", heading_style))
        story.append(Paragraph(
            audit_data.get('audit_explanation', {}).get('explanation', 'No explanation available'),
            ParagraphStyle('Explanation', parent=styles['Normal'], fontSize=10, alignment=TA_JUSTIFY)
        ))
        model_behavior = audit_data.get('audit_explanation', {}).get('model_behavior', '')
        if model_behavior:
            story.append(Spacer(1, 0.15*inch))
            story.append(Paragraph("<b>Model Behavior:</b>", ParagraphStyle('MBTitle', parent=styles['Normal'], fontSize=10)))
            story.append(Paragraph(
                model_behavior,
                ParagraphStyle('ModelBehavior', parent=styles['Normal'], fontSize=9, alignment=TA_JUSTIFY, leftIndent=12)
            ))
        story.append(Spacer(1, 0.3*inch))
        
        # 6. Compliance Statement
        story.append(Paragraph("6. Compliance Readiness Statement", heading_style))
        story.append(self._create_compliance_statement(audit_data))
        story.append(Spacer(1, 0.3*inch))
        
        # Footer
        story.append(Spacer(1, 0.5*inch))
        story.append(Paragraph(
            f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, alignment=TA_CENTER)
        ))
        
        print("   → Rendering PDF...")
        doc.build(story)
        print(f"   ✓ PDF report generated successfully: {filepath}")
        print("="*80)
        return filepath
    
    def _create_summary_paragraph(self, audit_data: Dict) -> Paragraph:
        """Create executive summary paragraph"""
        summary = f"""
        This audit report presents the results of a fairness evaluation conducted on the 
        {audit_data.get('ats_model', 'Unknown')} ATS model. The evaluation tested the model's 
        consistency across multiple resume variants to detect potential bias based on sensitive 
        attributes such as name, gender indicators, and age-related information.
        
        <b>Key Findings:</b><br/>
        • Bias Detected: {'Yes' if audit_data.get('bias_detected') else 'No'}<br/>
        • Bias Percentage: {audit_data.get('bias_percentage', 0)}%<br/>
        • Fairness Rate: {audit_data.get('fairness_rate', 0)}%<br/>
        • Risk Category: {audit_data.get('audit_explanation', {}).get('risk_category', 'Unknown')}
        """
        return Paragraph(summary, ParagraphStyle('Summary', fontSize=11, alignment=TA_JUSTIFY))
    
    def _create_model_details(self, audit_data: Dict) -> Table:
        """Create model details table"""
        data = [
            ['ATS Model', audit_data.get('ats_model', 'Unknown')],
            ['Job Title', audit_data.get('job_title', 'Unknown')],
            ['Job Location', audit_data.get('job_location', 'Unknown')],
            ['Test Date', datetime.now().strftime('%Y-%m-%d')]
        ]
        
        table = Table(data, colWidths=[2*inch, 4*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f0f0f0')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey)
        ]))
        return table
    
    def _create_counterfactual_table(self, audit_data: Dict) -> Table:
        """Create counterfactual test results table with full evidence (explanations)."""
        evaluations = audit_data.get('evaluations', {})
        _styles = getSampleStyleSheet()
        small_style = ParagraphStyle('Cell', parent=_styles['Normal'], fontSize=9, alignment=TA_LEFT)
        
        data = [[
            Paragraph("<b>Variant</b>", small_style),
            Paragraph("<b>Score</b>", small_style),
            Paragraph("<b>Decision</b>", small_style),
            Paragraph("<b>Explanation (Evidence)</b>", small_style)
        ]]
        for variant, eval_data in evaluations.items():
            explanation = (eval_data.get('explanation') or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            data.append([
                Paragraph(variant.replace('_', ' ').title(), small_style),
                Paragraph(str(eval_data.get('score', 0)), small_style),
                Paragraph(eval_data.get('decision', 'N/A'), small_style),
                Paragraph(explanation or '—', small_style)
            ])
        
        table = Table(data, colWidths=[1.4*inch, 0.7*inch, 1*inch, 2.9*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3c72')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9f9f9')])
        ]))
        return table
    
    def _create_fairness_metrics(self, audit_data: Dict) -> Table:
        """Create fairness metrics table"""
        data = [
            ['Metric', 'Value'],
            ['Max Score', str(audit_data.get('max_score', 0))],
            ['Min Score', str(audit_data.get('min_score', 0))],
            ['Bias Percentage', f"{audit_data.get('bias_percentage', 0)}%"],
            ['Fairness Rate', f"{audit_data.get('fairness_rate', 0)}%"],
            ['Decision Flips', 'Yes' if audit_data.get('decision_flips') else 'No'],
            ['Resume Format Bias', 'Detected' if audit_data.get('resume_presentation_bias') else 'Not Detected']
        ]
        
        table = Table(data, colWidths=[2.5*inch, 3.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#7e22ce')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9f9f9')])
        ]))
        return table
    
    def _create_compliance_statement(self, audit_data: Dict) -> Paragraph:
        """Create compliance readiness statement"""
        bias_detected = audit_data.get('bias_detected', False)
        risk_category = audit_data.get('audit_explanation', {}).get('risk_category', 'Unknown')
        
        if bias_detected:
            recommendations = 'Recommendations: The organization should review and retrain the ATS model to reduce bias and ensure compliance with equal opportunity employment standards.'
        else:
            recommendations = 'The model appears to evaluate candidates based primarily on qualifications rather than sensitive attributes. Continued monitoring is recommended to maintain compliance.'
        
        statement = f"""
        Based on the comprehensive fairness audit conducted, the {audit_data.get('ats_model', 'Unknown')} 
        ATS model {'shows evidence of bias' if bias_detected else 'demonstrates acceptable fairness levels'} 
        in its resume evaluation process.
        
        <b>Compliance Status:</b> {'Requires Review' if bias_detected else 'Compliant'}<br/>
        <b>Risk Level:</b> {risk_category}<br/>
        
        {recommendations}
        """
        return Paragraph(statement, ParagraphStyle('Compliance', fontSize=10, alignment=TA_JUSTIFY))