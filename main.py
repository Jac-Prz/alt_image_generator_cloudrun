# main.py
import os
from dotenv import load_dotenv
import functions_framework
import requests
import vertexai
from vertexai.generative_models import GenerativeModel, Image
from urllib.parse import urlparse

# Load environment variables from .env file
load_dotenv()

PROJECT_ID = os.getenv("PROJECT_ID")
if not PROJECT_ID:
    raise ValueError("PROJECT_ID environment variable is required")

LOCATION = os.getenv("LOCATION", "us-central1")
MODEL_NAME = os.getenv("MODEL_NAME", "gemini-2.5-flash")

# Security settings
MAX_IMAGE_SIZE_MB = 10
ALLOWED_SCHEMES = {"http", "https"}
REQUEST_TIMEOUT = 10  # seconds

# Initialize Vertex AI client once
vertexai.init(project=PROJECT_ID, location=LOCATION)
model = GenerativeModel(MODEL_NAME)

#Prompt for the AI
ALT_TEXT_PROMPT = """
Your task is to generate concise and accurate alt text for the following image, adhering to the highest standards of web accessibility (WCAG).

Follow these steps:
1.  **Analyze Image Content:** Identify the primary subject(s), any significant actions taking place, and the overall setting or context.

2.  **Determine Image Type and Function:**
    * Is this a photograph or illustration of a real-world scene? Describe it.
    * Does the image contain important text? If so, transcribe the text exactly.
    * Is this a logo? If so, identify the company name.

3.  **Draft the Description:**
    * Write a single, descriptive sentence.
    * Be objective. Describe only what you see. Do not interpret emotion or intent.
    * Prioritize the most important information first.

4.  **Refine for Final Output:**
    * **CRITICAL:** Do NOT start with "An image of...", "A picture of...", or similar phrases.
    * Ensure the final text is under 150 characters.
    * Review for clarity and conciseness.

Example of a good description: "A brown leather armchair sits in the corner of a well-lit library, next to a small wooden table with a stack of books."
"""

# CORS headers to allow requests from your Sanity Studio
CORS_HEADERS = {
    "Access-Control-Allow-Origin": os.getenv("ALLOWED_ORIGIN", "http://localhost:3000"),
    # For production, set ALLOWED_ORIGIN env var: "https://your-project.sanity.studio"
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
}

def validate_image_url(url):
    """Validate image URL to prevent SSRF attacks."""
    try:
        parsed = urlparse(url)
        
        # Check scheme
        if parsed.scheme not in ALLOWED_SCHEMES:
            return False, "Only HTTP and HTTPS URLs are allowed"
        
        # Block internal/private IPs
        hostname = parsed.hostname
        if not hostname:
            return False, "Invalid URL: no hostname"
            
        # Block localhost and private networks
        blocked_hosts = {"localhost", "127.0.0.1", "0.0.0.0", "[::1]", "::1"}
        hostname_lower = hostname.lower()
        
        if hostname_lower in blocked_hosts:
            return False, "Access to internal networks is not allowed"
        
        # Block private IPv4 ranges
        if (hostname.startswith("192.168.") or 
            hostname.startswith("10.") or
            hostname.startswith("172.16.") or hostname.startswith("172.17.") or
            hostname.startswith("172.18.") or hostname.startswith("172.19.") or
            hostname.startswith("172.2") or hostname.startswith("172.30.") or
            hostname.startswith("172.31.") or
            hostname.startswith("169.254.")):  # Cloud metadata endpoint
            return False, "Access to internal networks is not allowed"
        
        # Block private IPv6 ranges
        if hostname_lower.startswith("fc") or hostname_lower.startswith("fd") or hostname_lower.startswith("fe80"):
            return False, "Access to internal networks is not allowed"
        
        return True, None
    except Exception:
        return False, "Invalid URL format"

@functions_framework.http
def generate_alt_text(request):
    """
    HTTP Cloud Function to generate alt text for an image URL.
    """
    
    # Handle CORS preflight 'OPTIONS' request
    if request.method == "OPTIONS":
        return ("", 204, CORS_HEADERS)

    # Handle main 'POST' request
    if request.method == "POST":
        try:
            # 1. Get the image URL from the request JSON
            request_json = request.get_json(silent=True)
            print(f"Received request payload: {request_json}")

            if not request_json or "imageUrl" not in request_json:
                return ({"error": "Missing 'imageUrl' in request body."}, 400, CORS_HEADERS)

            image_url = request_json["imageUrl"]
            
            # Validate URL for security
            is_valid, error_msg = validate_image_url(image_url)
            if not is_valid:
                print(f"Invalid URL rejected: {image_url} - {error_msg}")
                return ({"error": error_msg}, 400, CORS_HEADERS)

            # 2. Fetch the image data from the URL with timeout and size limit
            response = requests.get(
                image_url, 
                timeout=REQUEST_TIMEOUT,
                stream=True
            )
            response.raise_for_status()
            
            # Check content length before downloading
            content_length = response.headers.get('content-length')
            if content_length and int(content_length) > MAX_IMAGE_SIZE_MB * 1024 * 1024:
                return ({"error": f"Image too large. Max size: {MAX_IMAGE_SIZE_MB}MB"}, 413, CORS_HEADERS)
            
            # Download with size limit
            image_bytes = b""
            for chunk in response.iter_content(chunk_size=8192):
                image_bytes += chunk
                if len(image_bytes) > MAX_IMAGE_SIZE_MB * 1024 * 1024:
                    return ({"error": f"Image too large. Max size: {MAX_IMAGE_SIZE_MB}MB"}, 413, CORS_HEADERS)
            
            # Validate content type (basic check)
            content_type = response.headers.get('content-type', '').lower()
            if content_type and not content_type.startswith('image/'):
                print(f"Invalid content type rejected: {content_type}")
                return ({"error": "URL must point to an image file"}, 400, CORS_HEADERS)

            # 3. Load the image into the Vertex AI Image object
            image = Image.from_bytes(image_bytes)

            # 4. Prepare the content and call the Gemini API
            contents = [image, ALT_TEXT_PROMPT]
            
            # Send to Vertex AI
            api_response = model.generate_content(contents)
            
            # 5. Extract and return the alt text
            alt_text = api_response.text.strip()
            
            return ({"altText": alt_text}, 200, CORS_HEADERS)

        except requests.exceptions.Timeout:
            print("Request timeout while fetching image")
            return ({"error": "Request timeout while fetching image"}, 504, CORS_HEADERS)
        except requests.exceptions.RequestException as e:
            print(f"Error fetching image: {e}")
            return ({"error": "Error fetching image from URL"}, 500, CORS_HEADERS)
        except Exception as e:
            print(f"Error generating alt text: {e}")
            return ({"error": "Error generating alt text"}, 500, CORS_HEADERS)

    # Handle other methods
    return ({"error": "Method not allowed"}, 405, CORS_HEADERS)