"""
Loan AI Application - Main Flask Application
Bug Fixes:
1. Always redirect to result page with clean reports
2. Auto-delete uploaded files after processing
3. Better error handling with proper reports
"""

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from werkzeug.utils import secure_filename
import os
import json
from datetime import datetime
from pathlib import Path
import shutil

# Import configuration
from config import Config

# Import Tesseract OCR Engine
from tesseract_engine.extractor import extract_text_from_files

# Import AI Analysis
from ai_engine.analyzer import analyze_customer_docs

# Initialize Flask app
app = Flask(__name__)
app.secret_key = Config.SECRET_KEY
app.config['UPLOAD_FOLDER'] = Config.UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = Config.MAX_CONTENT_LENGTH

# Create required directories
os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
os.makedirs('uploads/applications', exist_ok=True)
os.makedirs('data', exist_ok=True)

# Applications database file
APPLICATIONS_DB = 'data/applications.json'


# ============================================================
# SAFE JSON DATABASE FUNCTIONS
# ============================================================

def initialize_database():
    """Initialize the applications database file safely"""
    try:
        if not os.path.exists(APPLICATIONS_DB):
            print("📁 Initializing applications database...")
            with open(APPLICATIONS_DB, 'w', encoding='utf-8') as f:
                json.dump([], f, indent=2)
            print(f"✅ Database initialized: {APPLICATIONS_DB}")
        else:
            validate_database()
    except Exception as e:
        print(f"❌ Error initializing database: {str(e)}")
        backup_database()


def validate_database():
    """Validate that the database file contains valid JSON"""
    try:
        with open(APPLICATIONS_DB, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            
            if not content:
                print("⚠️  Database file is empty. Initializing...")
                with open(APPLICATIONS_DB, 'w', encoding='utf-8') as f:
                    json.dump([], f, indent=2)
                return
            
            data = json.loads(content)
            
            if not isinstance(data, list):
                print("⚠️  Database is not a list. Converting...")
                with open(APPLICATIONS_DB, 'w', encoding='utf-8') as f:
                    json.dump([], f, indent=2)
                return
            
            print(f"✅ Database validated: {len(data)} applications")
            
    except json.JSONDecodeError as e:
        print(f"❌ Database contains invalid JSON: {str(e)}")
        backup_database()
    except Exception as e:
        print(f"❌ Error validating database: {str(e)}")
        backup_database()


def backup_database():
    """Create a backup of the corrupted database and create a new one"""
    try:
        if os.path.exists(APPLICATIONS_DB):
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_path = f"data/applications_backup_{timestamp}.json"
            
            import shutil
            shutil.copy2(APPLICATIONS_DB, backup_path)
            print(f"📦 Corrupted database backed up to: {backup_path}")
        
        with open(APPLICATIONS_DB, 'w', encoding='utf-8') as f:
            json.dump([], f, indent=2)
        
        print("✅ New database created")
        
    except Exception as e:
        print(f"❌ Error backing up database: {str(e)}")


def read_database():
    """Safely read applications from database"""
    try:
        if not os.path.exists(APPLICATIONS_DB):
            print("⚠️  Database file not found. Creating new one...")
            initialize_database()
            return []
        
        with open(APPLICATIONS_DB, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        if not content:
            print("⚠️  Database file is empty")
            initialize_database()
            return []
        
        try:
            applications = json.loads(content)
        except json.JSONDecodeError as e:
            print(f"❌ JSON parsing error: {str(e)}")
            backup_database()
            return []
        
        if not isinstance(applications, list):
            print(f"⚠️  Database is not a list (type: {type(applications)})")
            backup_database()
            return []
        
        return applications
        
    except Exception as e:
        print(f"❌ Error reading database: {str(e)}")
        return []


def save_application_to_db(application_data):
    """Safely save application data to applications database"""
    try:
        if not isinstance(application_data, dict):
            print(f"❌ Invalid application data type: {type(application_data)}")
            return False
        
        required_fields = ['application_id', 'timestamp']
        for field in required_fields:
            if field not in application_data:
                print(f"⚠️  Missing required field: {field}")
                application_data[field] = 'unknown' if field == 'application_id' else datetime.now().isoformat()
        
        applications = read_database()
        applications.append(application_data)
        
        try:
            temp_file = APPLICATIONS_DB + '.tmp'
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(applications, f, indent=2, ensure_ascii=False)
            
            shutil.move(temp_file, APPLICATIONS_DB)
            
            print(f"✅ Application saved to database: {application_data['application_id']}")
            return True
            
        except Exception as e:
            print(f"❌ Error writing to database: {str(e)}")
            if os.path.exists(temp_file):
                os.remove(temp_file)
            return False
        
    except Exception as e:
        print(f"❌ Error saving to database: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def get_all_applications():
    """Retrieve all applications from database"""
    try:
        applications = read_database()
        return sorted(
            applications, 
            key=lambda x: x.get('timestamp', ''), 
            reverse=True
        )
    except Exception as e:
        print(f"❌ Error getting applications: {str(e)}")
        return []


def delete_application_from_db(application_id):
    """Delete an application from the database"""
    try:
        applications = read_database()
        original_count = len(applications)
        applications = [a for a in applications if a.get('application_id') != application_id]
        
        if len(applications) == original_count:
            print(f"⚠️  Application not found: {application_id}")
            return False
        
        with open(APPLICATIONS_DB, 'w', encoding='utf-8') as f:
            json.dump(applications, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Application deleted: {application_id}")
        return True
        
    except Exception as e:
        print(f"❌ Error deleting application: {str(e)}")
        return False


def save_json_safe(data, file_path):
    """Safely save data to JSON file with validation"""
    try:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        temp_file = file_path + '.tmp'
        
        with open(temp_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        shutil.move(temp_file, file_path)
        return True
        
    except Exception as e:
        print(f"❌ Error saving JSON to {file_path}: {str(e)}")
        if os.path.exists(temp_file):
            os.remove(temp_file)
        return False


def load_json_safe(file_path, default=None):
    """Safely load data from JSON file"""
    try:
        if not os.path.exists(file_path):
            print(f"⚠️  File not found: {file_path}")
            return default if default is not None else {}
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        if not content:
            print(f"⚠️  File is empty: {file_path}")
            return default if default is not None else {}
        
        return json.loads(content)
        
    except json.JSONDecodeError as e:
        print(f"❌ JSON parse error in {file_path}: {str(e)}")
        return default if default is not None else {}
    except Exception as e:
        print(f"❌ Error loading {file_path}: {str(e)}")
        return default if default is not None else {}


def cleanup_uploaded_files(file_paths):
    """
    Delete uploaded files after processing
    Keep only the extracted text and analysis result
    
    Args:
        file_paths (list): List of file paths to delete
    """
    try:
        deleted_count = 0
        for file_path in file_paths:
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                    deleted_count += 1
                    print(f"🗑️  Deleted: {os.path.basename(file_path)}")
                except Exception as e:
                    print(f"⚠️  Could not delete {file_path}: {str(e)}")
        
        print(f"✅ Cleanup complete: {deleted_count} file(s) deleted")
        
    except Exception as e:
        print(f"❌ Error during cleanup: {str(e)}")


def create_error_report(error_type, error_message, application_id):
    """
    Create a clean error report for display on result page
    
    Args:
        error_type (str): Type of error (e.g., "OCR_FAILED", "INVALID_FILES")
        error_message (str): Detailed error message
        application_id (str): Application ID
    
    Returns:
        dict: Error report in standard format
    """
    error_report = {
        "eligibility": "Not Eligible",
        "eligibility_reason": error_message,
        "employment_type": "Unknown",
        "applicant_name": "Not Available",
        "applicant_age": None,
        "gross_monthly_salary": None,
        "foir_percentage": None,
        "aadhar_masked": None,
        "pan_number": None,
        "pending_documents": [],
        "pending_forms": [],
        "probable_queries": [],
        "document_quality_issues": [],
        "additional_notes": "",
        "error": True,
        "error_type": error_type,
        "error_message": error_message,
        "analysis_metadata": {
            "application_id": application_id,
            "timestamp": datetime.now().isoformat(),
            "status": "failed"
        }
    }
    
    # Add specific pending documents based on error type
    if error_type == "NO_FILES":
        error_report["pending_documents"] = [
            "Aadhar Card",
            "PAN Card",
            "Salary Slips (Latest 3 months)",
            "Form 16 (Part A and Part B)",
            "Bank Statement (Latest 6 months)"
        ]
        error_report["probable_queries"] = [
            "No documents were uploaded",
            "Please upload all mandatory documents"
        ]
    
    elif error_type == "OCR_FAILED":
        error_report["document_quality_issues"] = [
            "Documents are unclear or unreadable",
            "OCR could not extract text from uploaded files",
            "Please upload high-quality scans (300 DPI recommended)"
        ]
        error_report["probable_queries"] = [
            "Document quality is too poor for text extraction",
            "Please re-upload clear, high-quality scans"
        ]
    
    elif error_type == "INVALID_FILES":
        error_report["document_quality_issues"] = [
            "Invalid file format detected",
            "Only PDF, JPG, PNG files are accepted"
        ]
        error_report["probable_queries"] = [
            "Please convert documents to PDF or JPG format",
            "Ensure all files are valid and not corrupted"
        ]
    
    return error_report


# Initialize database on startup
initialize_database()

# Validate configuration on startup
print("\n" + "="*70)
print("🚀 LOAN AI APPLICATION - Starting Up")
print("="*70)

is_valid_tesseract, message_tesseract = Config.validate_tesseract()
print(f"Tesseract OCR: {message_tesseract}")

is_valid_poppler, message_poppler = Config.validate_poppler()
status = "✅" if is_valid_poppler else "❌"
print(f"{status} Poppler: {message_poppler}")

is_valid_openai, message_openai = Config.validate_openai_credentials()
print(f"OpenAI API: {message_openai}")

print("="*70 + "\n")


def allowed_file(filename):
    """Check if uploaded file has an allowed extension"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS


@app.route('/')
def index():
    """Main landing page with upload form"""
    return render_template('index.html')


@app.route('/analyze', methods=['POST'])
def analyze():
    """
    Main analysis route - handles upload, OCR, and AI analysis
    Always creates a clean report (eligible or not eligible)
    """
    uploaded_file_paths = []
    application_id = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    try:
        # ============================================================
        # STEP 1: Validate File Upload
        # ============================================================
        if 'files' not in request.files:
            print("❌ No files in request")
            
            # Create error report
            error_report = create_error_report(
                "NO_FILES",
                "No files were uploaded. Please select documents to upload.",
                application_id
            )
            
            # Save error report
            app_result_path = os.path.join('uploads/applications', f'app_{application_id}.json')
            save_json_safe(error_report, app_result_path)
            save_json_safe(error_report, os.path.join(app.config['UPLOAD_FOLDER'], 'result.json'))
            
            # Save to database
            save_application_to_db({
                'application_id': application_id,
                'timestamp': datetime.now().isoformat(),
                'applicant_name': 'Not Available',
                'eligibility': 'Not Eligible',
                'employment_type': 'Unknown',
                'gross_monthly_salary': None,
                'files_uploaded': 0,
                'result_file': app_result_path,
                'text_file': None,
                'ocr_engine': 'N/A',
                'status': 'failed',
                'error': 'No files uploaded'
            })
            
            flash('No files were uploaded. Please upload documents.', 'warning')
            return redirect(url_for('result', app_id=application_id))
        
        files = request.files.getlist('files')
        
        if not files or files[0].filename == '':
            print("❌ No files selected")
            
            error_report = create_error_report(
                "NO_FILES",
                "No files were selected. Please choose files to upload.",
                application_id
            )
            
            app_result_path = os.path.join('uploads/applications', f'app_{application_id}.json')
            save_json_safe(error_report, app_result_path)
            save_json_safe(error_report, os.path.join(app.config['UPLOAD_FOLDER'], 'result.json'))
            
            save_application_to_db({
                'application_id': application_id,
                'timestamp': datetime.now().isoformat(),
                'applicant_name': 'Not Available',
                'eligibility': 'Not Eligible',
                'employment_type': 'Unknown',
                'gross_monthly_salary': None,
                'files_uploaded': 0,
                'result_file': app_result_path,
                'status': 'failed'
            })
            
            flash('No files were selected. Please choose files to upload.', 'warning')
            return redirect(url_for('result', app_id=application_id))
        
        print(f"\n📥 Application ID: {application_id}")
        print(f"📥 Received {len(files)} file(s) for upload")
        
        # ============================================================
        # STEP 2: Save Uploaded Files
        # ============================================================
        for file in files:
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                base, extension = os.path.splitext(filename)
                unique_filename = f"{base}_{application_id}{extension}"
                
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                file.save(file_path)
                uploaded_file_paths.append(file_path)
                
                print(f"✅ Saved: {unique_filename}")
            else:
                print(f"❌ Invalid file type: {file.filename}")
                
                # Cleanup already uploaded files
                cleanup_uploaded_files(uploaded_file_paths)
                
                error_report = create_error_report(
                    "INVALID_FILES",
                    f"Invalid file type '{file.filename}'. Only PDF, JPG, PNG files are allowed.",
                    application_id
                )
                
                app_result_path = os.path.join('uploads/applications', f'app_{application_id}.json')
                save_json_safe(error_report, app_result_path)
                save_json_safe(error_report, os.path.join(app.config['UPLOAD_FOLDER'], 'result.json'))
                
                save_application_to_db({
                    'application_id': application_id,
                    'timestamp': datetime.now().isoformat(),
                    'applicant_name': 'Not Available',
                    'eligibility': 'Not Eligible',
                    'employment_type': 'Unknown',
                    'files_uploaded': len(uploaded_file_paths),
                    'result_file': app_result_path,
                    'status': 'failed',
                    'error': 'Invalid file type'
                })
                
                flash(f'Invalid file type: {file.filename}. Only PDF, JPG, PNG allowed.', 'error')
                return redirect(url_for('result', app_id=application_id))
        
        if not uploaded_file_paths:
            error_report = create_error_report(
                "NO_FILES",
                "No valid files were uploaded.",
                application_id
            )
            
            app_result_path = os.path.join('uploads/applications', f'app_{application_id}.json')
            save_json_safe(error_report, app_result_path)
            save_json_safe(error_report, os.path.join(app.config['UPLOAD_FOLDER'], 'result.json'))
            
            flash('No valid files were uploaded.', 'warning')
            return redirect(url_for('result', app_id=application_id))
        
        # ============================================================
        # STEP 3: OCR Text Extraction
        # ============================================================
        print("\n🔍 Starting OCR extraction...")
        
        success, extracted_text, metadata_list = extract_text_from_files(
            uploaded_file_paths,
            tesseract_cmd=Config.TESSERACT_CMD,
            poppler_path=Config.POPPLER_PATH,
            lang=Config.TESSERACT_LANG,
            dpi=Config.PDF_DPI,
            save_individual=False  # Don't save individual files
        )
        
        if not success or not extracted_text.strip():
            print("❌ OCR extraction failed")
            
            # Cleanup uploaded files
            cleanup_uploaded_files(uploaded_file_paths)
            
            error_report = create_error_report(
                "OCR_FAILED",
                "OCR text extraction failed. Documents may be unclear, corrupted, or contain no readable text. Please upload high-quality scans (300 DPI recommended).",
                application_id
            )
            
            app_result_path = os.path.join('uploads/applications', f'app_{application_id}.json')
            save_json_safe(error_report, app_result_path)
            save_json_safe(error_report, os.path.join(app.config['UPLOAD_FOLDER'], 'result.json'))
            
            save_application_to_db({
                'application_id': application_id,
                'timestamp': datetime.now().isoformat(),
                'applicant_name': 'Not Available',
                'eligibility': 'Not Eligible',
                'employment_type': 'Unknown',
                'files_uploaded': len(uploaded_file_paths),
                'result_file': app_result_path,
                'status': 'failed',
                'error': 'OCR extraction failed'
            })
            
            flash('OCR extraction failed. Please ensure documents are clear and readable.', 'error')
            return redirect(url_for('result', app_id=application_id))
        
        # Save extracted text
        text_file_path = os.path.join(
            app.config['UPLOAD_FOLDER'],
            f'extracted_text_{application_id}.txt'
        )
        
        with open(text_file_path, 'w', encoding='utf-8') as f:
            f.write("="*70 + "\n")
            f.write("LOAN APPLICATION - EXTRACTED TEXT\n")
            f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Files: {len(uploaded_file_paths)}\n")
            f.write("="*70 + "\n\n")
            f.write(extracted_text)
        
        print(f"✅ Extracted {len(extracted_text)} characters")
        
        # ============================================================
        # STEP 4: AI Analysis
        # ============================================================
        print("\n🤖 Starting AI analysis...")
        
        analysis_result = analyze_customer_docs(extracted_text)
        
        # Validate analysis result
        if not analysis_result or not isinstance(analysis_result, dict):
            print("❌ Invalid analysis result")
            
            # Cleanup uploaded files
            cleanup_uploaded_files(uploaded_file_paths)
            
            error_report = create_error_report(
                "AI_FAILED",
                "AI analysis returned invalid data. Please try again or contact support.",
                application_id
            )
            
            app_result_path = os.path.join('uploads/applications', f'app_{application_id}.json')
            save_json_safe(error_report, app_result_path)
            save_json_safe(error_report, os.path.join(app.config['UPLOAD_FOLDER'], 'result.json'))
            
            save_application_to_db({
                'application_id': application_id,
                'timestamp': datetime.now().isoformat(),
                'applicant_name': 'Not Available',
                'eligibility': 'Not Eligible',
                'files_uploaded': len(uploaded_file_paths),
                'result_file': app_result_path,
                'text_file': text_file_path,
                'status': 'failed',
                'error': 'AI analysis failed'
            })
            
            flash('AI Analysis returned invalid data.', 'error')
            return redirect(url_for('result', app_id=application_id))
        
        # Check if AI returned an error
        if analysis_result.get('error'):
            print(f"❌ AI Analysis error: {analysis_result.get('error_message')}")
            
            # Cleanup uploaded files
            cleanup_uploaded_files(uploaded_file_paths)
            
            # Use the error report from analyzer or create new one
            error_report = analysis_result
            
            app_result_path = os.path.join('uploads/applications', f'app_{application_id}.json')
            save_json_safe(error_report, app_result_path)
            save_json_safe(error_report, os.path.join(app.config['UPLOAD_FOLDER'], 'result.json'))
            
            save_application_to_db({
                'application_id': application_id,
                'timestamp': datetime.now().isoformat(),
                'applicant_name': error_report.get('applicant_name', 'Not Available'),
                'eligibility': 'Not Eligible',
                'files_uploaded': len(uploaded_file_paths),
                'result_file': app_result_path,
                'text_file': text_file_path,
                'status': 'failed',
                'error': error_report.get('error_message')
            })
            
            flash('AI Analysis completed. Please review the report.', 'warning')
            return redirect(url_for('result', app_id=application_id))
        
        # ============================================================
        # STEP 5: Save Results
        # ============================================================
        
        app_result_path = os.path.join(
            'uploads/applications',
            f'app_{application_id}.json'
        )
        
        save_success = save_json_safe(analysis_result, app_result_path)
        if not save_success:
            print("⚠️  Warning: Could not save application result file")
        
        current_result_path = os.path.join(
            app.config['UPLOAD_FOLDER'], 
            'result.json'
        )
        save_json_safe(analysis_result, current_result_path)
        
        print(f"💾 Results saved to: {app_result_path}")
        
        # ============================================================
        # STEP 6: Save to Database
        # ============================================================
        
        application_data = {
            'application_id': application_id,
            'timestamp': datetime.now().isoformat(),
            'applicant_name': analysis_result.get('applicant_name') or 'Unknown',
            'eligibility': analysis_result.get('eligibility') or 'Not Eligible',
            'employment_type': analysis_result.get('employment_type') or 'Unknown',
            'gross_monthly_salary': analysis_result.get('gross_monthly_salary'),
            'foir_percentage': analysis_result.get('foir_percentage'),
            'files_uploaded': len(uploaded_file_paths),
            'result_file': app_result_path,
            'text_file': text_file_path,
            'ocr_engine': 'Tesseract-OCR',
            'status': 'completed'
        }
        
        db_success = save_application_to_db(application_data)
        if not db_success:
            print("⚠️  Warning: Application not saved to database")
        
        # ============================================================
        # STEP 7: CLEANUP UPLOADED FILES
        # ============================================================
        print("\n🗑️  Cleaning up uploaded files...")
        cleanup_uploaded_files(uploaded_file_paths)
        
        # ============================================================
        # STEP 8: Summary
        # ============================================================
        print("\n" + "="*70)
        print("📊 ANALYSIS COMPLETE")
        print("="*70)
        print(f"Application ID: {application_id}")
        print(f"Applicant: {analysis_result.get('applicant_name', 'Unknown')}")
        print(f"Eligibility: {analysis_result.get('eligibility')}")
        print(f"Files Cleaned Up: {len(uploaded_file_paths)}")
        print("="*70 + "\n")
        
        # ============================================================
        # STEP 9: Redirect to Result Page
        # ============================================================
        eligibility = analysis_result.get('eligibility', 'Not Eligible')
        
        if eligibility == 'Eligible':
            flash('✅ Application processed successfully! Customer is Eligible for loan.', 'success')
        else:
            flash('⚠️ Application processed. Customer is Not Eligible. Please review the report for details.', 'warning')
        
        return redirect(url_for('result', app_id=application_id))
        
    except Exception as e:
        print(f"❌ Unexpected Error: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Cleanup uploaded files in case of error
        cleanup_uploaded_files(uploaded_file_paths)
        
        # Create error report
        error_report = create_error_report(
            "SYSTEM_ERROR",
            f"An unexpected system error occurred: {str(e)}",
            application_id
        )
        
        app_result_path = os.path.join('uploads/applications', f'app_{application_id}.json')
        save_json_safe(error_report, app_result_path)
        save_json_safe(error_report, os.path.join(app.config['UPLOAD_FOLDER'], 'result.json'))
        
        save_application_to_db({
            'application_id': application_id,
            'timestamp': datetime.now().isoformat(),
            'applicant_name': 'Not Available',
            'eligibility': 'Not Eligible',
            'files_uploaded': len(uploaded_file_paths),
            'result_file': app_result_path,
            'status': 'failed',
            'error': str(e)
        })
        
        flash('An unexpected error occurred. Please check the report for details.', 'error')
        return redirect(url_for('result', app_id=application_id))


@app.route('/result')
@app.route('/result/<app_id>')
def result(app_id=None):
    """Display analysis result page - always shows a clean report"""
    try:
        if app_id:
            result_file = f'uploads/applications/app_{app_id}.json'
        else:
            result_file = 'uploads/result.json'
        
        analysis = load_json_safe(result_file, default=None)
        
        if not analysis:
            flash('No analysis results found. Please upload documents first.', 'warning')
            return redirect(url_for('index'))
        
        # Load extracted text preview
        extracted_text_preview = None
        if app_id:
            text_file = f'uploads/extracted_text_{app_id}.txt'
            if os.path.exists(text_file):
                try:
                    with open(text_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                        extracted_text_preview = content[:1000] if len(content) > 1000 else content
                except:
                    pass
        
        return render_template(
            'result.html',
            analysis=analysis,
            extracted_text=extracted_text_preview,
            app_id=app_id or 'current'
        )
        
    except Exception as e:
        print(f"❌ Error loading result: {str(e)}")
        flash('Error loading analysis results', 'error')
        return redirect(url_for('index'))


@app.route('/reject')
def reject():
    """Display rejection/error page (legacy route - now redirects to result)"""
    # Redirect to result page instead
    return redirect(url_for('result'))


@app.route('/dashboard')
def dashboard():
    """Admin dashboard - shows all processed applications"""
    try:
        applications = get_all_applications()
        
        total_apps = len(applications)
        eligible_count = len([a for a in applications if a.get('eligibility') == 'Eligible'])
        not_eligible_count = total_apps - eligible_count
        
        stats = {
            'total': total_apps,
            'eligible': eligible_count,
            'not_eligible': not_eligible_count,
            'eligible_percentage': (eligible_count / total_apps * 100) if total_apps > 0 else 0
        }
        
        return render_template(
            'dashboard.html',
            applications=applications,
            stats=stats
        )
        
    except Exception as e:
        print(f"❌ Error loading dashboard: {str(e)}")
        flash('Error loading dashboard', 'error')
        return render_template('dashboard.html', applications=[], stats={
            'total': 0,
            'eligible': 0,
            'not_eligible': 0,
            'eligible_percentage': 0
        })


@app.route('/api/application/<app_id>')
def get_application_json(app_id):
    """API endpoint to get application JSON data"""
    try:
        result_file = f'uploads/applications/app_{app_id}.json'
        data = load_json_safe(result_file, default=None)
        
        if not data:
            return jsonify({'error': 'Application not found'}), 404
        
        return jsonify(data)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/delete/<app_id>', methods=['POST'])
def delete_application(app_id):
    """Delete an application and its associated files"""
    try:
        # Delete from database
        success = delete_application_from_db(app_id)
        
        if success:
            # Delete associated files
            result_file = f'uploads/applications/app_{app_id}.json'
            text_file = f'uploads/extracted_text_{app_id}.txt'
            
            if os.path.exists(result_file):
                os.remove(result_file)
                print(f"🗑️  Deleted result file: {result_file}")
            
            if os.path.exists(text_file):
                os.remove(text_file)
                print(f"🗑️  Deleted text file: {text_file}")
            
            flash(f'Application {app_id} deleted successfully', 'success')
        else:
            flash(f'Failed to delete application {app_id}', 'error')
        
    except Exception as e:
        flash(f'Error deleting application: {str(e)}', 'error')
    
    return redirect(url_for('dashboard'))


# Error handlers
@app.errorhandler(413)
def too_large(e):
    flash(f'File size exceeds maximum limit ({Config.MAX_FILE_SIZE_MB}MB)', 'error')
    return redirect(url_for('index'))


@app.errorhandler(404)
def page_not_found(e):
    return redirect(url_for('index'))


@app.errorhandler(500)
def internal_error(e):
    flash('Internal server error occurred', 'error')
    return redirect(url_for('index'))


if __name__ == '__main__':
    print("\n🚀 Starting Loan AI Application...")
    print("📍 Access the app at: http://localhost:5000")
    print("📊 Dashboard at: http://localhost:5000/dashboard")
    print("Press CTRL+C to quit\n")
    
    app.run(debug=Config.DEBUG, host='0.0.0.0', port=5000)