"""
Tesseract OCR Extractor Module (Updated with Poppler Configuration)
Extracts text from PDF and image files using Tesseract-OCR
Includes proper Poppler configuration for Windows
"""

import os
import sys
import pytesseract
from PIL import Image
from pdf2image import convert_from_path
from typing import List, Dict, Tuple, Optional
import tempfile
from pathlib import Path
import platform


class TesseractOCRExtractor:
    """
    Tesseract OCR Extractor Class
    Handles text extraction from documents with proper Poppler configuration
    """
    
    def __init__(
        self, 
        tesseract_cmd: Optional[str] = None, 
        poppler_path: Optional[str] = None,
        lang: str = 'eng'
    ):
        """
        Initialize Tesseract OCR Extractor
        
        Args:
            tesseract_cmd (str, optional): Path to tesseract executable
            poppler_path (str, optional): Path to poppler bin folder (Windows)
            lang (str): Language for OCR (default: 'eng' for English)
        """
        self.lang = lang
        self.poppler_path = poppler_path
        
        # Set Tesseract command path if provided
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        
        # Auto-detect Poppler on Windows if not provided
        if self.poppler_path is None and platform.system() == 'Windows':
            self.poppler_path = self._find_poppler_windows()
        
        # Verify installations
        self._verify_tesseract()
        self._verify_poppler()
    
    
    def _find_poppler_windows(self) -> Optional[str]:
        """
        Auto-detect Poppler installation on Windows
        
        Returns:
            str: Path to poppler bin folder or None
        """
        common_paths = [
            r'C:\Program Files\poppler-23.11.0\Library\bin',
            r'C:\Program Files\poppler\Library\bin',
            r'C:\Program Files (x86)\poppler\Library\bin',
            r'C:\poppler\Library\bin',
            r'C:\poppler-23.11.0\Library\bin',
        ]
        
        for path in common_paths:
            if os.path.exists(path) and os.path.exists(os.path.join(path, 'pdfinfo.exe')):
                print(f"✅ Found Poppler at: {path}")
                return path
        
        return None
    
    
    def _verify_tesseract(self):
        """Verify Tesseract installation"""
        try:
            version = pytesseract.get_tesseract_version()
            print(f"✅ Tesseract OCR initialized (Version: {version})")
        except Exception as e:
            raise RuntimeError(
                f"❌ Tesseract-OCR not found!\n"
                f"Error: {str(e)}\n\n"
                f"Installation instructions:\n"
                f"  Windows: https://github.com/UB-Mannheim/tesseract/wiki\n"
                f"  Linux: sudo apt-get install tesseract-ocr\n"
                f"  macOS: brew install tesseract"
            )
    
    
    def _verify_poppler(self):
        """Verify Poppler installation (for PDF processing)"""
        if platform.system() != 'Windows':
            # On Linux/Mac, poppler-utils should be in PATH
            print("✅ Poppler check skipped (Linux/macOS - using system poppler-utils)")
            return
        
        # Windows-specific Poppler verification
        if self.poppler_path:
            pdfinfo_path = os.path.join(self.poppler_path, 'pdfinfo.exe')
            if os.path.exists(pdfinfo_path):
                print(f"✅ Poppler found at: {self.poppler_path}")
            else:
                print(f"⚠️  Warning: Poppler path specified but pdfinfo.exe not found")
                print(f"   Path: {self.poppler_path}")
        else:
            print("⚠️  Warning: Poppler path not configured!")
            print("   PDF processing may fail.")
            print("   Please install Poppler and configure POPPLER_PATH in .env")
    
    
    def extract_text_from_image(self, image_path: str) -> Tuple[bool, str, Dict]:
        """
        Extract text from a single image file
        
        Args:
            image_path (str): Path to the image file
        
        Returns:
            tuple: (success: bool, extracted_text: str, metadata: dict)
        """
        try:
            file_name = os.path.basename(image_path)
            print(f"\n📄 Processing image: {file_name}")
            
            # Open image
            image = Image.open(image_path)
            
            # Get image info
            width, height = image.size
            file_size = os.path.getsize(image_path)
            
            print(f"   Size: {width}x{height}, Format: {image.format}")
            
            # Preprocess image for better OCR (optional)
            image = self._preprocess_image(image)
            
            # Extract text using Tesseract
            text = pytesseract.image_to_string(image, lang=self.lang)
            
            # Clean text
            text = self._clean_text(text)
            
            metadata = {
                'file_name': file_name,
                'file_type': 'image',
                'file_size_bytes': file_size,
                'image_width': width,
                'image_height': height,
                'image_format': image.format,
                'pages_processed': 1,
                'text_length': len(text),
                'status': 'success'
            }
            
            print(f"✅ Extracted {len(text)} characters from {file_name}")
            
            return True, text, metadata
            
        except Exception as e:
            print(f"❌ Error processing image {image_path}: {str(e)}")
            return False, "", {
                'error': str(e), 
                'file_name': os.path.basename(image_path),
                'status': 'failed'
            }
    
    
    def extract_text_from_pdf(self, pdf_path: str, dpi: int = 300) -> Tuple[bool, str, Dict]:
        """
        Extract text from a PDF file
        Converts PDF pages to images and then extracts text
        
        Args:
            pdf_path (str): Path to the PDF file
            dpi (int): DPI for PDF to image conversion (default: 300)
        
        Returns:
            tuple: (success: bool, extracted_text: str, metadata: dict)
        """
        try:
            file_name = os.path.basename(pdf_path)
            file_size = os.path.getsize(pdf_path)
            
            print(f"\n📄 Processing PDF: {file_name}")
            print(f"   File size: {file_size / 1024:.2f} KB")
            print(f"   Converting PDF to images (DPI: {dpi})...")
            
            # Convert PDF pages to images
            # Use poppler_path for Windows
            convert_kwargs = {'dpi': dpi}
            if self.poppler_path:
                convert_kwargs['poppler_path'] = self.poppler_path
            
            try:
                images = convert_from_path(pdf_path, **convert_kwargs)
            except Exception as pdf_error:
                # Provide detailed error message
                error_msg = str(pdf_error)
                if 'poppler' in error_msg.lower() or 'pdfinfo' in error_msg.lower():
                    raise RuntimeError(
                        f"❌ Poppler not found or not configured properly!\n\n"
                        f"Original error: {error_msg}\n\n"
                        f"Solutions:\n"
                        f"1. Install Poppler for Windows:\n"
                        f"   Download from: https://github.com/oschwartz10612/poppler-windows/releases/\n"
                        f"   Extract to: C:\\Program Files\\poppler-23.11.0\\\n\n"
                        f"2. Add to Windows PATH:\n"
                        f"   Add this path to System Environment Variables:\n"
                        f"   C:\\Program Files\\poppler-23.11.0\\Library\\bin\n\n"
                        f"3. Or configure in .env file:\n"
                        f"   POPPLER_PATH=C:\\Program Files\\poppler-23.11.0\\Library\\bin\n\n"
                        f"4. Restart your terminal/IDE after installation"
                    )
                else:
                    raise pdf_error
            
            total_pages = len(images)
            print(f"   Total pages: {total_pages}")
            
            all_text = []
            
            # Process each page
            for page_num, image in enumerate(images, start=1):
                print(f"   Processing page {page_num}/{total_pages}...")
                
                # Preprocess image
                image = self._preprocess_image(image)
                
                # Extract text from page image
                page_text = pytesseract.image_to_string(image, lang=self.lang)
                
                # Add page separator
                page_header = f"\n{'='*50}\n📄 PAGE {page_num}\n{'='*50}\n"
                all_text.append(page_header)
                all_text.append(page_text)
            
            # Combine all text
            combined_text = '\n'.join(all_text)
            combined_text = self._clean_text(combined_text)
            
            metadata = {
                'file_name': file_name,
                'file_type': 'pdf',
                'file_size_bytes': file_size,
                'pages_processed': total_pages,
                'text_length': len(combined_text),
                'dpi_used': dpi,
                'status': 'success'
            }
            
            print(f"✅ Extracted {len(combined_text)} characters from {total_pages} pages")
            
            return True, combined_text, metadata
            
        except Exception as e:
            print(f"❌ Error processing PDF {pdf_path}: {str(e)}")
            return False, "", {
                'error': str(e), 
                'file_name': os.path.basename(pdf_path),
                'status': 'failed'
            }
    
    
    def extract_text_from_file(self, file_path: str, dpi: int = 300) -> Tuple[bool, str, Dict]:
        """
        Extract text from a file (automatically detects PDF or image)
        
        Args:
            file_path (str): Path to the file
            dpi (int): DPI for PDF conversion (default: 300)
        
        Returns:
            tuple: (success: bool, extracted_text: str, metadata: dict)
        """
        if not os.path.exists(file_path):
            return False, "", {
                'error': f'File not found: {file_path}',
                'status': 'failed'
            }
        
        # Get file extension
        file_extension = os.path.splitext(file_path)[1].lower()
        
        # Route to appropriate extractor
        if file_extension == '.pdf':
            return self.extract_text_from_pdf(file_path, dpi=dpi)
        elif file_extension in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif']:
            return self.extract_text_from_image(file_path)
        else:
            error_msg = f'Unsupported file type: {file_extension}'
            print(f"❌ {error_msg}")
            return False, "", {
                'error': error_msg,
                'file_name': os.path.basename(file_path),
                'status': 'failed'
            }
    
    
    def extract_from_multiple_files(
        self, 
        file_paths: List[str], 
        dpi: int = 300,
        save_individual: bool = True
    ) -> Tuple[bool, str, List[Dict]]:
        """
        Extract text from multiple files and combine
        
        Args:
            file_paths (list): List of file paths
            dpi (int): DPI for PDF conversion
            save_individual (bool): Save individual text files for each input file
        
        Returns:
            tuple: (overall_success: bool, combined_text: str, metadata_list: list)
        """
        combined_text = []
        metadata_list = []
        overall_success = True
        
        print(f"\n{'='*70}")
        print(f"🚀 Starting OCR extraction for {len(file_paths)} file(s)")
        print(f"{'='*70}")
        
        for i, file_path in enumerate(file_paths, 1):
            print(f"\n[{i}/{len(file_paths)}] Processing file...")
            
            success, text, metadata = self.extract_text_from_file(file_path, dpi=dpi)
            
            if success:
                # Add file separator
                file_header = f"\n{'='*70}\n📁 FILE: {metadata['file_name']}\n{'='*70}\n"
                combined_text.append(file_header)
                combined_text.append(text)
                combined_text.append("\n")
                
                # Save individual text file if requested
                if save_individual:
                    self._save_individual_text(file_path, text)
                
                metadata_list.append(metadata)
            else:
                print(f"⚠️  Failed to extract text from {file_path}")
                metadata_list.append(metadata)
                overall_success = False
        
        # Combine all text
        final_text = '\n'.join(combined_text)
        
        print(f"\n{'='*70}")
        print(f"✅ OCR Extraction Complete")
        print(f"{'='*70}")
        print(f"📊 Total files processed: {len(file_paths)}")
        successful = len([m for m in metadata_list if m.get('status') == 'success'])
        print(f"📊 Successful extractions: {successful}")
        print(f"📊 Failed extractions: {len(file_paths) - successful}")
        print(f"📊 Total characters extracted: {len(final_text)}")
        print(f"{'='*70}\n")
        
        return overall_success, final_text, metadata_list
    
    
    def _save_individual_text(self, file_path: str, text: str):
        """
        Save extracted text to individual .txt file
        
        Args:
            file_path (str): Original file path
            text (str): Extracted text
        """
        try:
            # Create output filename
            base_name = os.path.splitext(os.path.basename(file_path))[0]
            output_dir = os.path.dirname(file_path)
            output_file = os.path.join(output_dir, f"{base_name}_extracted.txt")
            
            # Save text
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(text)
            
            print(f"   💾 Saved to: {output_file}")
            
        except Exception as e:
            print(f"   ⚠️  Warning: Could not save individual text file: {str(e)}")
    
    
    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Preprocess image for better OCR accuracy
        
        Args:
            image (PIL.Image): Input image
        
        Returns:
            PIL.Image: Preprocessed image
        """
        try:
            from PIL import ImageEnhance, ImageFilter
            
            # Convert to grayscale
            if image.mode != 'L':
                image = image.convert('L')
            
            # Increase contrast
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(1.5)
            
            # Sharpen
            image = image.filter(ImageFilter.SHARPEN)
            
            return image
        except:
            # If preprocessing fails, return original
            return image
    
    
    def _clean_text(self, text: str) -> str:
        """
        Clean extracted text
        
        Args:
            text (str): Raw extracted text
        
        Returns:
            str: Cleaned text
        """
        import re
        
        # Remove excessive blank lines (more than 2 consecutive newlines)
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Remove trailing/leading whitespace from each line
        lines = [line.rstrip() for line in text.split('\n')]
        text = '\n'.join(lines)
        
        return text.strip()


# Convenience functions for easy import

def extract_text_from_file(
    file_path: str, 
    tesseract_cmd: Optional[str] = None,
    poppler_path: Optional[str] = None,
    lang: str = 'eng',
    dpi: int = 300
) -> Tuple[bool, str, Dict]:
    """
    Convenience function to extract text from a single file
    
    Args:
        file_path (str): Path to file
        tesseract_cmd (str, optional): Path to tesseract executable
        poppler_path (str, optional): Path to poppler bin folder (Windows)
        lang (str): Language code (default: 'eng')
        dpi (int): DPI for PDF conversion
    
    Returns:
        tuple: (success: bool, extracted_text: str, metadata: dict)
    """
    try:
        extractor = TesseractOCRExtractor(
            tesseract_cmd=tesseract_cmd, 
            poppler_path=poppler_path,
            lang=lang
        )
        return extractor.extract_text_from_file(file_path, dpi=dpi)
    except Exception as e:
        print(f"❌ OCR Initialization Error: {str(e)}")
        return False, "", {"error": str(e), "status": "failed"}


def extract_text_from_files(
    file_paths: List[str],
    tesseract_cmd: Optional[str] = None,
    poppler_path: Optional[str] = None,
    lang: str = 'eng',
    dpi: int = 300,
    save_individual: bool = True
) -> Tuple[bool, str, List[Dict]]:
    """
    Convenience function to extract text from multiple files
    
    Args:
        file_paths (list): List of file paths to process
        tesseract_cmd (str, optional): Path to tesseract executable
        poppler_path (str, optional): Path to poppler bin folder (Windows)
        lang (str): Language code (default: 'eng')
        dpi (int): DPI for PDF conversion
        save_individual (bool): Save individual text files
    
    Returns:
        tuple: (success: bool, combined_text: str, metadata_list: list)
    """
    try:
        extractor = TesseractOCRExtractor(
            tesseract_cmd=tesseract_cmd,
            poppler_path=poppler_path,
            lang=lang
        )
        return extractor.extract_from_multiple_files(
            file_paths, 
            dpi=dpi, 
            save_individual=save_individual
        )
    except Exception as e:
        print(f"❌ OCR Initialization Error: {str(e)}")
        return False, "", [{"error": str(e), "status": "failed"}]


# Test function
if __name__ == "__main__":
    """Test the Tesseract extractor"""
    print("🧪 Testing Tesseract OCR Extractor with Poppler\n")
    
    # Test files
    test_files = [
        'uploads/sample.pdf',
        'uploads/sample.jpg'
    ]
    
    # Filter existing files
    test_files = [f for f in test_files if os.path.exists(f)]
    
    if test_files:
        success, text, metadata = extract_text_from_files(test_files)
        
        if success:
            print("\n📝 EXTRACTED TEXT PREVIEW:")
            print("-" * 70)
            preview = text[:500] if len(text) > 500 else text
            print(preview)
            if len(text) > 500:
                print("\n... (truncated)")
            print("-" * 70)
        else:
            print("\n❌ Extraction failed")
            print("Metadata:", metadata)
    else:
        print("⚠️  No test files found")
        print("Please add sample files to uploads/ folder")