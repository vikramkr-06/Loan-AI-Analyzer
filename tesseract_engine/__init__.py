"""
Tesseract OCR Engine Package
Replaces AWS Textract for local text extraction from PDFs and images
"""

from .extractor import (
    extract_text_from_file,
    extract_text_from_files,
    TesseractOCRExtractor
)

__all__ = [
    'extract_text_from_file',
    'extract_text_from_files',
    'TesseractOCRExtractor'
]

__version__ = '1.0.0'