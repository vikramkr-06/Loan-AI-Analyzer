"""
AI Engine Package
Contains OCR and AI analysis modules for loan eligibility
"""

from .ocr_reader import extract_text_from_files, TextractOCRReader
from .analyzer import analyze_customer_docs, LoanEligibilityAnalyzer

__all__ = [
    'extract_text_from_files', 
    'TextractOCRReader',
    'analyze_customer_docs',
    'LoanEligibilityAnalyzer'
]
__version__ = '2.0.0'