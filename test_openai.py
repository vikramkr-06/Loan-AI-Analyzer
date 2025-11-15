"""Test OpenAI client initialization"""

from openai import OpenAI
from config import Config
import os

# Set proxy if configured
if Config.HTTP_PROXY:
    os.environ['HTTP_PROXY'] = Config.HTTP_PROXY
if Config.HTTPS_PROXY:
    os.environ['HTTPS_PROXY'] = Config.HTTPS_PROXY

# Initialize client
try:
    client = OpenAI(api_key=Config.OPENAI_API_KEY)
    print("✅ OpenAI client initialized successfully!")
    
    # Test with a simple request
    response = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": "Say hello!"}],
        max_tokens=10
    )
    
    print(f"✅ Test request successful!")
    print(f"Response: {response.choices[0].message.content}")
    
except Exception as e:
    print(f"❌ Error: {str(e)}")