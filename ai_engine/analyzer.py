"""
AI Analyzer Module using OpenAI ChatGPT API
Updated to use OpenAI SDK v1.0+ (fixes proxies error)
"""

import json
import re
import os
from typing import Dict, List, Optional
from datetime import datetime
from openai import OpenAI
from config import Config


class LoanEligibilityAnalyzer:
    """
    Loan Eligibility Analyzer using OpenAI GPT Models
    Applies business rules and AI analysis to determine loan eligibility
    """
    
    # Business Rules Configuration
    RULES = {
        "salaried": {
            "foir_percent": 60,
            "max_age": 60,
            "max_tenure_years": 30,
            "mandatory_docs": [
                "Aadhar Card",
                "PAN Card",
                "Latest 3 months salary slips",
                "Form 16 (Part A and Part B)",
                "Latest 6 months bank statement"
            ],
            "conditional_docs": {
                "job_experience_less_than_3_years": [
                    "Appointment Letter",
                    "Resume/CV"
                ]
            }
        },
        "self_employed": {
            "foir_ltv_max_sum": 140,
            "max_foir_percent": 90,
            "max_age": 70,
            "mandatory_docs": [
                "Aadhar Card",
                "PAN Card",
                "ITR of last 3 years",
                "Business proof documents",
                "Latest 12 months bank statement"
            ]
        },
        "salary_calculation": {
            "fixed_portion_percentage": 100,
            "variable_portion_percentage": 50,
            "variable_avg_months": 6,
            "variable_avg_months_fallback": 3
        },
        "data_masking": {
            "aadhar_show_last_digits": 4
        }
    }
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the analyzer with OpenAI API client
        
        Args:
            api_key (str, optional): OpenAI API key. Uses Config if not provided.
        """
        # Validate API key
        if api_key:
            self.api_key = api_key
        else:
            is_valid, message = Config.validate_openai_credentials()
            if not is_valid:
                raise ValueError(f"OpenAI Configuration Error: {message}")
            self.api_key = Config.OPENAI_API_KEY
        
        # Set up proxy if configured (via environment variables)
        self._setup_proxy()
        
        # Initialize OpenAI client (v1.0+ syntax)
        try:
            self.client = OpenAI(api_key=self.api_key)
            self.model = Config.OPENAI_MODEL
            print(f"✅ OpenAI client initialized successfully (Model: {self.model})")
        except Exception as e:
            raise ConnectionError(f"Failed to initialize OpenAI client: {str(e)}")
    
    
    def _setup_proxy(self):
        """
        Set up proxy configuration using environment variables
        (OpenAI SDK v1.0+ uses environment variables for proxy settings)
        """
        # Check if proxy is configured in Config
        http_proxy = getattr(Config, 'HTTP_PROXY', None)
        https_proxy = getattr(Config, 'HTTPS_PROXY', None)
        
        if http_proxy:
            os.environ['HTTP_PROXY'] = http_proxy
            print(f"🔧 HTTP Proxy configured: {http_proxy}")
        
        if https_proxy:
            os.environ['HTTPS_PROXY'] = https_proxy
            print(f"🔧 HTTPS Proxy configured: {https_proxy}")
    
    
    def _build_system_prompt(self) -> str:
        """
        Build comprehensive system prompt with business rules
        
        Returns:
            str: System prompt for ChatGPT
        """
        system_prompt = f"""You are an expert AI loan analyst for a financial institution. Your task is to analyze extracted text from customer loan application documents and determine eligibility based on strict business rules.

**BUSINESS RULES:**

**1. SALARIED/EMPLOYED CUSTOMERS:**
   - FOIR (Fixed Obligation to Income Ratio): Maximum {self.RULES['salaried']['foir_percent']}%
   - Maximum Age: {self.RULES['salaried']['max_age']} years
   - Maximum Loan Tenure: {self.RULES['salaried']['max_tenure_years']} years (subject to max age {self.RULES['salaried']['max_age']})
   - Mandatory Documents:
     {chr(10).join(f"     • {doc}" for doc in self.RULES['salaried']['mandatory_docs'])}
   - Conditional Documents (if job experience < 3 years):
     {chr(10).join(f"     • {doc}" for doc in self.RULES['salaried']['conditional_docs']['job_experience_less_than_3_years'])}

**2. GROSS MONTHLY SALARY CALCULATION (Salaried):**
   - Fixed Portion: {self.RULES['salary_calculation']['fixed_portion_percentage']}% of fixed salary component
   - Variable Portion: {self.RULES['salary_calculation']['variable_portion_percentage']}% of average of last {self.RULES['salary_calculation']['variable_avg_months']} months
     (or {self.RULES['salary_calculation']['variable_avg_months_fallback']} months if only 3 months data available)
   - Formula: Gross Monthly Salary = (Fixed × 100%) + (Variable Avg × 50%)

**3. SELF-EMPLOYED/BUSINESS CUSTOMERS:**
   - FOIR + LTV ≤ {self.RULES['self_employed']['foir_ltv_max_sum']}%
   - Maximum FOIR: {self.RULES['self_employed']['max_foir_percent']}%
   - Maximum Age: {self.RULES['self_employed']['max_age']} years
   - Mandatory Documents:
     {chr(10).join(f"     • {doc}" for doc in self.RULES['self_employed']['mandatory_docs'])}

**4. DATA PRIVACY:**
   - Aadhar Number: Show only last {self.RULES['data_masking']['aadhar_show_last_digits']} digits (e.g., XXXX-XXXX-1234)
   - Never display full Aadhar numbers in output

**5. DOCUMENT VERIFICATION:**
   - Check for all mandatory documents based on employment type
   - Identify missing or incomplete documents
   - Flag documents with quality issues (unclear scans, missing pages)

**6. FORM COMPLETENESS:**
   - Verify all required form fields are filled
   - Identify missing signatures, dates, or declarations
   - Check for consistency across documents

**7. PROBABLE QUERIES (Risk Assessment):**
   - Analyze past file queries if provided
   - Check for credit utilization issues
   - Verify employment continuity
   - Check for unexplained gaps in income
   - Flag any discrepancies or red flags
   - Assess debt-to-income ratio concerns

**OUTPUT FORMAT:**
You MUST respond with a valid JSON object only (no additional text). Use this exact structure:

{{
    "employment_type": "Salaried" or "Self-Employed",
    "eligibility": "Eligible" or "Not Eligible",
    "eligibility_reason": "Brief explanation of eligibility decision",
    "applicant_name": "Extracted name from documents",
    "applicant_age": Extracted age as integer or null,
    "gross_monthly_salary": Calculated gross monthly salary as integer or null,
    "foir_percentage": Calculated FOIR as float or null,
    "aadhar_masked": "XXXX-XXXX-1234 format" or null,
    "pan_number": "Extracted PAN" or null,
    "pending_documents": ["List of missing mandatory documents"],
    "pending_forms": ["List of incomplete forms or missing form fields"],
    "probable_queries": ["List of potential issues, risks, or clarifications needed"],
    "document_quality_issues": ["List of document quality problems if any"],
    "additional_notes": "Any other important observations"
}}

**IMPORTANT:**
- Be strict with business rules
- If critical documents are missing, mark as "Not Eligible"
- Calculate exact gross monthly salary if salary slips are available
- Always mask Aadhar numbers
- Provide actionable feedback in probable_queries
- If information is not available, use null or empty arrays
"""
        return system_prompt
    
    
    def _build_user_prompt(self, extracted_text: str, past_queries: Optional[List[str]] = None) -> str:
        """
        Build user prompt with extracted text and context
        
        Args:
            extracted_text (str): OCR extracted text from documents
            past_queries (list, optional): Historical queries from previous applications
        
        Returns:
            str: User prompt for ChatGPT
        """
        user_prompt = f"""**EXTRACTED TEXT FROM CUSTOMER DOCUMENTS:**

{extracted_text}

---

"""
        
        if past_queries and len(past_queries) > 0:
            user_prompt += f"""**PAST FILE QUERIES (Historical Issues):**

{chr(10).join(f"• {query}" for query in past_queries)}

---

"""
        
        user_prompt += """**YOUR TASK:**

Analyze the above extracted text carefully and provide a comprehensive loan eligibility assessment following all business rules. 

1. Identify the employment type (Salaried or Self-Employed)
2. Extract all relevant information (name, age, salary, documents present)
3. Calculate gross monthly salary if applicable
4. Check for all mandatory documents
5. Identify missing documents and incomplete forms
6. Assess risks and generate probable queries
7. Make final eligibility decision

Respond ONLY with the JSON object as specified in the system prompt. No additional commentary."""
        
        return user_prompt
    
    
    def analyze(
        self, 
        extracted_text: str, 
        past_queries: Optional[List[str]] = None,
        temperature: float = 0.3,
        max_tokens: int = 2000
    ) -> Dict:
        """
        Main analysis function - sends request to OpenAI and parses response
        
        Args:
            extracted_text (str): OCR extracted text from documents
            past_queries (list, optional): Historical queries from previous applications
            temperature (float): OpenAI temperature parameter (0.0-1.0, lower = more deterministic)
            max_tokens (int): Maximum tokens in response
        
        Returns:
            dict: Structured analysis result
        """
        try:
            print("\n" + "="*70)
            print("🤖 STARTING AI ANALYSIS WITH OPENAI")
            print("="*70)
            print(f"Model: {self.model}")
            print(f"Temperature: {temperature}")
            print(f"Input text length: {len(extracted_text)} characters")
            print("="*70 + "\n")
            
            # Build prompts
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_user_prompt(extracted_text, past_queries)
            
            # Call OpenAI API (v1.0+ syntax)
            print("📡 Sending request to OpenAI API...")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"}  # Ensures JSON response
            )
            
            # Extract response
            assistant_message = response.choices[0].message.content
            
            print("✅ Received response from OpenAI")
            print(f"📊 Tokens used: {response.usage.total_tokens} (Prompt: {response.usage.prompt_tokens}, Completion: {response.usage.completion_tokens})")
            
            # Parse JSON response
            try:
                result = json.loads(assistant_message)
            except json.JSONDecodeError as e:
                print(f"❌ Failed to parse JSON response: {str(e)}")
                print(f"Raw response: {assistant_message[:500]}...")
                raise ValueError("OpenAI returned invalid JSON")
            
            # Add metadata
            result['analysis_metadata'] = {
                'model': self.model,
                'timestamp': datetime.now().isoformat(),
                'tokens_used': response.usage.total_tokens,
                'extraction_text_length': len(extracted_text)
            }
            
            # Post-process and validate
            result = self._post_process_result(result)
            
            print("\n" + "="*70)
            print("✅ AI ANALYSIS COMPLETED SUCCESSFULLY")
            print("="*70)
            print(f"Eligibility: {result.get('eligibility', 'Unknown')}")
            print(f"Employment Type: {result.get('employment_type', 'Unknown')}")
            print(f"Pending Documents: {len(result.get('pending_documents', []))}")
            print(f"Probable Queries: {len(result.get('probable_queries', []))}")
            print("="*70 + "\n")
            
            return result
            
        except Exception as e:
            print(f"❌ AI Analysis Error: {str(e)}")
            raise
    
    
    def _post_process_result(self, result: Dict) -> Dict:
        """
        Post-process and validate the AI result
        
        Args:
            result (dict): Raw result from OpenAI
        
        Returns:
            dict: Validated and cleaned result
        """
        # Ensure all required fields exist
        default_structure = {
            "employment_type": "Unknown",
            "eligibility": "Not Eligible",
            "eligibility_reason": "Insufficient information",
            "applicant_name": None,
            "applicant_age": None,
            "gross_monthly_salary": None,
            "foir_percentage": None,
            "aadhar_masked": None,
            "pan_number": None,
            "pending_documents": [],
            "pending_forms": [],
            "probable_queries": [],
            "document_quality_issues": [],
            "additional_notes": ""
        }
        
        # Merge with defaults
        for key, default_value in default_structure.items():
            if key not in result:
                result[key] = default_value
        
        # Validate Aadhar masking
        if result.get('aadhar_masked'):
            result['aadhar_masked'] = self._validate_aadhar_masking(result['aadhar_masked'])
        
        # Ensure lists are actually lists
        for list_field in ['pending_documents', 'pending_forms', 'probable_queries', 'document_quality_issues']:
            if not isinstance(result.get(list_field), list):
                result[list_field] = []
        
        return result
    
    
    def _validate_aadhar_masking(self, aadhar: str) -> str:
        """
        Ensure Aadhar number is properly masked
        
        Args:
            aadhar (str): Aadhar number (may be masked or unmasked)
        
        Returns:
            str: Properly masked Aadhar (XXXX-XXXX-1234)
        """
        # Remove any spaces or hyphens
        clean = re.sub(r'[\s-]', '', aadhar)
        
        # If it's a 12-digit number, mask it
        if re.match(r'^\d{12}$', clean):
            last_4 = clean[-4:]
            return f"XXXX-XXXX-{last_4}"
        
        # If already masked, ensure correct format
        if 'X' in aadhar:
            # Extract last 4 digits
            digits = re.findall(r'\d{4}$', clean)
            if digits:
                return f"XXXX-XXXX-{digits[0]}"
        
        # Return as-is if can't process
        return aadhar


def analyze_customer_docs(
    extracted_text: str, 
    api_key: Optional[str] = None,
    past_queries: Optional[List[str]] = None,
    save_to_file: Optional[str] = None
) -> Dict:
    """
    Convenience function to analyze customer documents
    
    Args:
        extracted_text (str): OCR extracted text from documents
        api_key (str, optional): OpenAI API key. Uses Config if not provided.
        past_queries (list, optional): Historical queries from previous applications
        save_to_file (str, optional): Path to save JSON result
    
    Returns:
        dict: Analysis result with eligibility and recommendations
    
    Example:
        >>> result = analyze_customer_docs(extracted_text)
        >>> print(result['eligibility'])
        'Eligible'
    """
    try:
        # Initialize analyzer
        analyzer = LoanEligibilityAnalyzer(api_key=api_key)
        
        # Perform analysis
        result = analyzer.analyze(extracted_text, past_queries=past_queries)
        
        # Save to file if requested
        if save_to_file:
            with open(save_to_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            print(f"💾 Analysis result saved to: {save_to_file}")
        
        return result
        
    except Exception as e:
        print(f"❌ Analysis Error: {str(e)}")
        return {
            "error": True,
            "error_message": str(e),
            "eligibility": "Not Eligible",
            "eligibility_reason": "Analysis failed due to technical error",
            "employment_type": "Unknown",
            "applicant_name": None,
            "applicant_age": None,
            "gross_monthly_salary": None,
            "foir_percentage": None,
            "aadhar_masked": None,
            "pan_number": None,
            "pending_documents": [],
            "pending_forms": [],
            "probable_queries": ["Analysis system error - please try again"],
            "document_quality_issues": [],
            "additional_notes": f"Technical error: {str(e)}"
        }


# Test function for development
if __name__ == "__main__":
    """
    Test the analyzer independently
    """
    print("🧪 Testing Loan Eligibility Analyzer\n")
    
    # Validate configuration
    is_valid, message = Config.validate_openai_credentials()
    print(f"OpenAI Config: {message}\n")
    
    if is_valid:
        # Sample extracted text for testing
        sample_text = """
        SALARY SLIP - JANUARY 2024
        Employee Name: Rajesh Kumar
        Employee ID: EMP12345
        PAN: ABCDE1234F
        Aadhar: 1234 5678 9012
        
        Designation: Senior Software Engineer
        Department: Technology
        Date of Joining: 15-Jan-2021
        
        EARNINGS:
        Basic Salary: ₹80,000
        HRA: ₹32,000
        Special Allowance: ₹15,000
        Variable Pay: ₹20,000
        
        GROSS SALARY: ₹1,47,000
        
        DEDUCTIONS:
        PF: ₹9,600
        Professional Tax: ₹200
        TDS: ₹12,000
        
        NET SALARY: ₹1,25,200
        
        ---
        BANK STATEMENT - HDFC BANK
        Account Holder: Rajesh Kumar
        Account Number: 1234567890
        Statement Period: July 2023 - December 2023
        
        Average Monthly Credit: ₹1,25,000
        EMI Outflow: ₹35,000/month
        """
        
        # Test analysis
        result = analyze_customer_docs(
            extracted_text=sample_text,
            past_queries=["Verify employment continuity", "Check credit score"],
            save_to_file="test_result.json"
        )
        
        # Display result
        print("\n" + "="*70)
        print("📋 ANALYSIS RESULT")
        print("="*70)
        print(json.dumps(result, indent=2))
        print("="*70)