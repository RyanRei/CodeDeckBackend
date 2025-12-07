# test_gemini.py
import google.generativeai as genai
from src.codeDeck.settings import settings

print(f"1. Checking API Key...")
if not settings.GEMINI_API_KEY:
    print("❌ Error: GEMINI_API_KEY is missing.")
else:
    print(f"✅ Key found.")
    
    try:
        genai.configure(api_key=settings.GEMINI_API_KEY)
        
        print("2. Listing available models...")
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                print(f"   - {m.name}")

    except Exception as e:
        print(f"❌ Error: {e}")