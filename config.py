"""
Configuration Management for Loan AI Application
Updated with proxy support for OpenAI
"""

import os
from dotenv import load_dotenv
import platform

# Load environment variables
load_dotenv()


class Config:
    """Application configuration class"""
    
    # Flask Settings
    SECRET_KEY = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    
    # Tesseract OCR Configuration
    TESSERACT_CMD = os.getenv('TESSERACT_CMD', None)
    TESSERACT_LANG = os.getenv('TESSERACT_LANG', 'eng')
    PDF_DPI = int(os.getenv('PDF_DPI', '300'))
    
    # Poppler Configuration (for PDF processing)
    POPPLER_PATH = os.getenv('POPPLER_PATH', None)
    
    # OpenAI API Configuration
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4-turbo-preview')
    
    # Proxy Configuration (optional - for OpenAI API requests)
    HTTP_PROXY = os.getenv('HTTP_PROXY', None)
    HTTPS_PROXY = os.getenv('HTTPS_PROXY', None)
    
    # File Upload Settings
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', 'uploads')
    MAX_FILE_SIZE_MB = int(os.getenv('MAX_FILE_SIZE_MB', '16'))
    MAX_CONTENT_LENGTH = MAX_FILE_SIZE_MB * 1024 * 1024
    ALLOWED_EXTENSIONS = {'pdf', 'jpg', 'jpeg', 'png'}
    
    # Processed Files
    PROCESSED_TEXT_FILE = 'processed_text.txt'
    ANALYSIS_RESULT_FILE = 'analysis_result.json'
    
    # Auto-detect Tesseract on Windows
    if TESSERACT_CMD is None and platform.system() == 'Windows':
        common_paths = [
            r'C:\Program Files\Tesseract-OCR\tesseract.exe',
            r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
        ]
        for path in common_paths:
            if os.path.exists(path):
                TESSERACT_CMD = path
                break
    
    # Auto-detect Poppler on Windows
    if POPPLER_PATH is None and platform.system() == 'Windows':
        common_paths = [
            r'C:\Program Files\poppler-23.11.0\Library\bin',
            r'C:\Program Files\poppler\Library\bin',
            r'C:\Program Files (x86)\poppler\Library\bin',
            r'C:\poppler\Library\bin',
        ]
        for path in common_paths:
            if os.path.exists(path) and os.path.exists(os.path.join(path, 'pdfinfo.exe')):
                POPPLER_PATH = path
                break
    
    @staticmethod
    def validate_tesseract():
        """Validate Tesseract installation"""
        try:
            import pytesseract
            
            if Config.TESSERACT_CMD:
                pytesseract.pytesseract.tesseract_cmd = Config.TESSERACT_CMD
            
            version = pytesseract.get_tesseract_version()
            return True, f"Tesseract OCR found (Version: {version})"
            
        except Exception as e:
            return False, f"Tesseract OCR not found: {str(e)}"
    
    @staticmethod
    def validate_poppler():
        """Validate Poppler installation"""
        if platform.system() != 'Windows':
            return True, "Poppler check skipped (Linux/macOS)"
        
        if Config.POPPLER_PATH:
            pdfinfo = os.path.join(Config.POPPLER_PATH, 'pdfinfo.exe')
            if os.path.exists(pdfinfo):
                return True, f"Poppler found at: {Config.POPPLER_PATH}"
            else:
                return False, f"Poppler path invalid: {Config.POPPLER_PATH}"
        else:
            return False, "Poppler not configured (PDF processing will fail)"
    
    @staticmethod
    def validate_openai_credentials():
        """Validate OpenAI API key"""
        if not Config.OPENAI_API_KEY:
            return False, "OPENAI_API_KEY not found in environment variables"
        
        if not Config.OPENAI_API_KEY.startswith('sk-'):
            return False, "OPENAI_API_KEY appears to be invalid (should start with 'sk-')"
        
        return True, "OpenAI API key validated"


# Validate on import
if __name__ != '__main__':
    print("\n" + "="*70)
    print("🔧 CONFIGURATION VALIDATION")
    print("="*70)
    
    # Validate Tesseract
    is_valid, message = Config.validate_tesseract()
    print(f"Tesseract: {message}")
    if Config.TESSERACT_CMD:
        print(f"  Path: {Config.TESSERACT_CMD}")
    
    # Validate Poppler
    is_valid, message = Config.validate_poppler()
    status = "✅" if is_valid else "❌"
    print(f"{status} Poppler: {message}")
    if Config.POPPLER_PATH:
        print(f"  Path: {Config.POPPLER_PATH}")
    
    # Validate OpenAI
    is_valid, message = Config.validate_openai_credentials()
    print(f"OpenAI: {message}")
    
    # Display proxy configuration if set
    if Config.HTTP_PROXY or Config.HTTPS_PROXY:
        print("\n🔧 Proxy Configuration:")
        if Config.HTTP_PROXY:
            print(f"  HTTP_PROXY: {Config.HTTP_PROXY}")
        if Config.HTTPS_PROXY:
            print(f"  HTTPS_PROXY: {Config.HTTPS_PROXY}")
    
    print("="*70 + "\n")