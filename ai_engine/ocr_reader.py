"""
OCR Reader Module using AWS Textract
Extracts text from PDF and image files (JPG, PNG)
"""

import boto3
import os
from typing import List, Dict, Tuple
from botocore.exceptions import BotoCoreError, ClientError
from config import Config


class TextractOCRReader:
    """
    AWS Textract OCR Reader Class
    Handles text extraction from documents using AWS Textract service
    """
    
    def __init__(self):
        """
        Initialize Textract client with AWS credentials
        """
        # Validate AWS credentials before initializing
        is_valid, message = Config.validate_aws_credentials()
        if not is_valid:
            raise ValueError(f"AWS Configuration Error: {message}")
        
        # Initialize AWS Textract client
        try:
            self.textract_client = boto3.client(
                'textract',
                **Config.get_aws_config()
            )
            print("✅ AWS Textract client initialized successfully")
        except Exception as e:
            raise ConnectionError(f"Failed to initialize AWS Textract client: {str(e)}")
    
    
    def extract_text_from_file(self, file_path: str) -> Tuple[bool, str, Dict]:
        """
        Extract text from a single file using AWS Textract
        
        Args:
            file_path (str): Path to the file (PDF or image)
        
        Returns:
            tuple: (success: bool, extracted_text: str, metadata: dict)
        """
        try:
            # Validate file exists
            if not os.path.exists(file_path):
                return False, "", {"error": f"File not found: {file_path}"}
            
            # Read file as bytes
            with open(file_path, 'rb') as file:
                file_bytes = file.read()
            
            # Get file extension
            file_extension = os.path.splitext(file_path)[1].lower()
            file_name = os.path.basename(file_path)
            
            print(f"\n📄 Processing: {file_name} ({len(file_bytes)} bytes)")
            
            # Call AWS Textract based on file type
            if file_extension == '.pdf':
                response = self._extract_from_pdf(file_bytes)
            elif file_extension in ['.jpg', '.jpeg', '.png']:
                response = self._extract_from_image(file_bytes)
            else:
                return False, "", {"error": f"Unsupported file type: {file_extension}"}
            
            # Parse response and extract text
            extracted_text = self._parse_textract_response(response)
            
            # Metadata
            metadata = {
                "file_name": file_name,
                "file_size_bytes": len(file_bytes),
                "file_type": file_extension,
                "pages_processed": response.get('DocumentMetadata', {}).get('Pages', 1),
                "blocks_detected": len(response.get('Blocks', [])),
                "text_length": len(extracted_text)
            }
            
            print(f"✅ Extracted {len(extracted_text)} characters from {file_name}")
            
            return True, extracted_text, metadata
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            print(f"❌ AWS Textract Error [{error_code}]: {error_message}")
            return False, "", {"error": f"Textract API Error: {error_message}"}
        
        except BotoCoreError as e:
            print(f"❌ AWS Connection Error: {str(e)}")
            return False, "", {"error": f"AWS Connection Error: {str(e)}"}
        
        except Exception as e:
            print(f"❌ Unexpected Error: {str(e)}")
            return False, "", {"error": f"Unexpected error: {str(e)}"}
    
    
    def _extract_from_image(self, image_bytes: bytes) -> Dict:
        """
        Extract text from image using Textract detect_document_text
        
        Args:
            image_bytes (bytes): Image file bytes
        
        Returns:
            dict: Textract API response
        """
        print("🖼️  Using Textract detect_document_text for image...")
        
        response = self.textract_client.detect_document_text(
            Document={'Bytes': image_bytes}
        )
        
        return response
    
    
    def _extract_from_pdf(self, pdf_bytes: bytes) -> Dict:
        """
        Extract text from PDF using Textract detect_document_text
        Note: For multi-page PDFs, Textract requires S3 or async processing
        This implementation handles single-page PDFs via direct bytes
        
        Args:
            pdf_bytes (bytes): PDF file bytes
        
        Returns:
            dict: Textract API response
        """
        print("📑 Using Textract detect_document_text for PDF...")
        
        # For synchronous processing, AWS Textract supports single-page PDFs via bytes
        # For multi-page PDFs, you'd need to use S3 + async processing
        try:
            response = self.textract_client.detect_document_text(
                Document={'Bytes': pdf_bytes}
            )
            return response
        
        except ClientError as e:
            # If PDF is multi-page, Textract will reject it
            if 'multi-page' in str(e).lower() or 'InvalidParameterException' in str(e):
                print("⚠️  Multi-page PDF detected. Using fallback method...")
                # Fallback: Could implement S3 upload + async processing here
                # For now, we'll try to handle it gracefully
                raise ValueError("Multi-page PDFs require S3-based processing. Please upload single-page PDFs or images.")
            raise
    
    
    def _parse_textract_response(self, response: Dict) -> str:
        """
        Parse Textract API response and extract text content
        
        Args:
            response (dict): Textract API response
        
        Returns:
            str: Extracted text content
        """
        lines = []
        
        # Textract returns blocks of different types: PAGE, LINE, WORD
        # We'll extract LINE blocks to maintain structure
        for block in response.get('Blocks', []):
            if block['BlockType'] == 'LINE':
                lines.append(block.get('Text', ''))
        
        # Combine all lines with newlines
        extracted_text = '\n'.join(lines)
        
        return extracted_text.strip()
    
    
    def extract_from_multiple_files(self, file_paths: List[str]) -> Tuple[bool, str, List[Dict]]:
        """
        Extract text from multiple files and combine
        
        Args:
            file_paths (list): List of file paths
        
        Returns:
            tuple: (overall_success: bool, combined_text: str, metadata_list: list)
        """
        combined_text = []
        metadata_list = []
        overall_success = True
        
        print(f"\n{'='*60}")
        print(f"🚀 Starting OCR extraction for {len(file_paths)} file(s)")
        print(f"{'='*60}")
        
        for i, file_path in enumerate(file_paths, 1):
            print(f"\n[{i}/{len(file_paths)}] Processing file...")
            
            success, text, metadata = self.extract_text_from_file(file_path)
            
            if success:
                # Add separator between documents
                file_header = f"\n{'='*50}\n📄 FILE: {metadata['file_name']}\n{'='*50}\n"
                combined_text.append(file_header)
                combined_text.append(text)
                combined_text.append("\n")
                
                metadata_list.append(metadata)
            else:
                print(f"⚠️  Failed to extract text from {file_path}")
                metadata_list.append(metadata)
                overall_success = False
        
        # Combine all extracted text
        final_text = '\n'.join(combined_text)
        
        print(f"\n{'='*60}")
        print(f"✅ OCR Extraction Complete")
        print(f"{'='*60}")
        print(f"📊 Total files processed: {len(file_paths)}")
        print(f"📊 Successful extractions: {len([m for m in metadata_list if 'error' not in m])}")
        print(f"📊 Total characters extracted: {len(final_text)}")
        print(f"{'='*60}\n")
        
        return overall_success, final_text, metadata_list


# Convenience function for easy import
def extract_text_from_files(file_paths: List[str]) -> Tuple[bool, str, List[Dict]]:
    """
    Convenience function to extract text from multiple files
    
    Args:
        file_paths (list): List of file paths to process
    
    Returns:
        tuple: (success: bool, combined_text: str, metadata: list)
    
    Example:
        >>> success, text, metadata = extract_text_from_files(['doc1.pdf', 'doc2.jpg'])
        >>> if success:
        >>>     print(text)
    """
    try:
        ocr_reader = TextractOCRReader()
        return ocr_reader.extract_from_multiple_files(file_paths)
    except Exception as e:
        print(f"❌ OCR Initialization Error: {str(e)}")
        return False, "", [{"error": str(e)}]


# Test function for development
if __name__ == "__main__":
    """
    Test the OCR reader independently
    """
    print("🧪 Testing AWS Textract OCR Reader\n")
    
    # Validate configuration
    is_valid, message = Config.validate_aws_credentials()
    print(f"AWS Config: {message}\n")
    
    if is_valid:
        # Test with sample files (update paths as needed)
        test_files = [
            'uploads/sample.pdf',
            'uploads/sample.jpg'
        ]
        
        success, text, metadata = extract_text_from_files(test_files)
        
        if success:
            print("\n📝 EXTRACTED TEXT PREVIEW:")
            print("-" * 60)
            print(text[:500] + "..." if len(text) > 500 else text)
            print("-" * 60)
        else:
            print("\n❌ Extraction failed. Check the errors above.")