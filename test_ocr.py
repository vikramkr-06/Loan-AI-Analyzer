"""
Test script to verify Tesseract and Poppler configuration
"""

import os
import sys

# Add project to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tesseract_engine.extractor import extract_text_from_file, TesseractOCRExtractor
from config import Config


def test_configuration():
    """Test Tesseract and Poppler configuration"""
    print("="*70)
    print("🧪 TESTING OCR CONFIGURATION")
    print("="*70)
    
    # Test Tesseract
    is_valid, message = Config.validate_tesseract()
    print(f"\n1️⃣ Tesseract: {message}")
    if Config.TESSERACT_CMD:
        print(f"   Path: {Config.TESSERACT_CMD}")
    
    # Test Poppler
    is_valid, message = Config.validate_poppler()
    status = "✅" if is_valid else "❌"
    print(f"\n2️⃣ {status} Poppler: {message}")
    if Config.POPPLER_PATH:
        print(f"   Path: {Config.POPPLER_PATH}")
        
        # Check if executables exist
        executables = ['pdfinfo.exe', 'pdftoppm.exe', 'pdfimages.exe']
        for exe in executables:
            exe_path = os.path.join(Config.POPPLER_PATH, exe)
            exists = "✅" if os.path.exists(exe_path) else "❌"
            print(f"   {exists} {exe}: {exe_path}")
    
    print("\n" + "="*70)


def test_image_extraction():
    """Test image OCR"""
    print("\n🖼️  Testing Image OCR...")
    
    # Create a test image file if it doesn't exist
    test_file = 'uploads/test_image.jpg'
    
    if not os.path.exists(test_file):
        print(f"⚠️  Test image not found: {test_file}")
        print("   Please add a test image to continue")
        return False
    
    success, text, metadata = extract_text_from_file(
        test_file,
        tesseract_cmd=Config.TESSERACT_CMD,
        poppler_path=Config.POPPLER_PATH
    )
    
    if success:
        print(f"✅ Image OCR successful!")
        print(f"   Extracted {len(text)} characters")
        print(f"\n   Preview:\n   {text[:200]}...")
        return True
    else:
        print(f"❌ Image OCR failed: {metadata.get('error')}")
        return False


def test_pdf_extraction():
    """Test PDF OCR"""
    print("\n📄 Testing PDF OCR...")
    
    test_file = 'uploads/test_pdf.pdf'
    
    if not os.path.exists(test_file):
        print(f"⚠️  Test PDF not found: {test_file}")
        print("   Please add a test PDF to continue")
        return False
    
    success, text, metadata = extract_text_from_file(
        test_file,
        tesseract_cmd=Config.TESSERACT_CMD,
        poppler_path=Config.POPPLER_PATH,
        dpi=200  # Lower DPI for faster testing
    )
    
    if success:
        print(f"✅ PDF OCR successful!")
        print(f"   Pages processed: {metadata.get('pages_processed')}")
        print(f"   Extracted {len(text)} characters")
        print(f"\n   Preview:\n   {text[:200]}...")
        return True
    else:
        print(f"❌ PDF OCR failed!")
        print(f"   Error: {metadata.get('error')}")
        return False


def main():
    """Run all tests"""
    print("\n" + "="*70)
    print("🚀 OCR TESTING SUITE")
    print("="*70)
    
    # Test configuration
    test_configuration()
    
    # Test image extraction
    image_success = test_image_extraction()
    
    # Test PDF extraction
    pdf_success = test_pdf_extraction()
    
    # Summary
    print("\n" + "="*70)
    print("📊 TEST SUMMARY")
    print("="*70)
    print(f"Image OCR: {'✅ Passed' if image_success else '❌ Failed'}")
    print(f"PDF OCR:   {'✅ Passed' if pdf_success else '❌ Failed'}")
    print("="*70 + "\n")
    
    if image_success and pdf_success:
        print("🎉 All tests passed! Your OCR setup is working correctly.")
    elif image_success:
        print("⚠️  Image OCR works, but PDF OCR failed.")
        print("   Please check Poppler installation and configuration.")
    else:
        print("❌ OCR tests failed. Please check your configuration.")


if __name__ == "__main__":
    main()