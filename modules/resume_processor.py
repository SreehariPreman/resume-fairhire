"""
Resume Normalization Module
Converts resume PDF into plain semantic content
"""
import PyPDF2
import pdfplumber
import re
from typing import Dict, Optional


class ResumeProcessor:
    """Handles resume parsing and normalization"""
    
    def __init__(self):
        self.text_content = ""
    
    def extract_text_from_pdf(self, filepath: str) -> str:
        """Extract text content from PDF resume"""
        print("\n" + "="*80)
        print("STEP 1: RESUME & JD INGESTION - Extracting text from PDF")
        print("="*80)
        print(f"📄 Processing file: {filepath}")
        text = ""
        
        # Try pdfplumber first (better for complex layouts)
        try:
            print("   → Attempting extraction with pdfplumber...")
            with pdfplumber.open(filepath) as pdf:
                for page in pdf.pages:
                    text += page.extract_text() + "\n"
            print("   ✓ Successfully extracted text using pdfplumber")
        except Exception as e:
            # Fallback to PyPDF2
            print(f"   ⚠ pdfplumber failed: {str(e)}")
            try:
                print("   → Attempting extraction with PyPDF2...")
                with open(filepath, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    for page in pdf_reader.pages:
                        text += page.extract_text() + "\n"
                print("   ✓ Successfully extracted text using PyPDF2")
            except Exception as e2:
                print(f"   ✗ Both extraction methods failed: {str(e2)}")
                raise Exception(f"Failed to extract text from PDF: {str(e2)}")
        
        # Normalize text
        print("   → Normalizing text (removing extra whitespace)...")
        text = re.sub(r'\s+', ' ', text)  # Normalize whitespace
        text = text.strip()
        
        self.text_content = text
        print(f"   ✓ Extracted {len(text)} characters, {len(text.split())} words")
        print("="*80)
        return text
    
    def normalize_resume(self, filepath: str) -> Dict[str, str]:
        """
        Normalize resume into plain semantic content
        Returns structured resume data
        """
        print("\n" + "="*80)
        print("STEP 2: RESUME NORMALIZATION - Converting to plain semantic content")
        print("="*80)
        raw_text = self.extract_text_from_pdf(filepath)
        
        result = {
            "raw_text": raw_text,
            "normalized_text": raw_text,
            "word_count": len(raw_text.split()),
            "char_count": len(raw_text)
        }
        
        print(f"   ✓ Resume normalized: {result['word_count']} words, {result['char_count']} characters")
        print("="*80)
        return result