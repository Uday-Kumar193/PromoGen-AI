
from utils.gemini_analyzer import get_gemini_client, MODEL_NAME, API_KEY

print("Checking Gemini configuration...")

if API_KEY:
    print("API key loaded successfully.")
else:
    print("API key not found.")

print("Model:", MODEL_NAME)

try:
    client = get_gemini_client()
    print("Gemini client initialized successfully.")
except Exception as error:
    print("Gemini initialization failed:", error)
