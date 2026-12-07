import os
from dotenv import load_dotenv
from google import genai

# Read GEMINI_API_KEY from the .env file
load_dotenv()

# Create a client: our connection to Gemini
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

MODEL = "gemini-3.5-flash-lite"

# Send one message and get one reply
response = client.models.generate_content(
    model=MODEL,
    contents="Say hello and tell me in one sentence what you can do.",
)

print(response.text)