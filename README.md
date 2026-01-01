# Alt Text Generator API

A production-ready Google Cloud Function that automatically generates accessible alt text for images using Google's Gemini AI model via Vertex AI. Built with security, reliability, and web accessibility standards in mind.

Perfect for integrating with CMSs like Sanity Studio, content management systems, or any application requiring automated, WCAG-compliant image descriptions.

## Features

- 🤖 **AI-Powered**: Uses Google's Gemini 2.5 Flash model for intelligent image analysis
- ♿ **WCAG Compliant**: Generates alt text following web accessibility standards (under 150 characters)
- 🔒 **Security Hardened**: Multiple layers of protection against common vulnerabilities
- 🚀 **Cloud Function**: Serverless deployment on Google Cloud Platform with auto-scaling
- 🔄 **CORS Enabled**: Ready for browser-based integrations with configurable origins
- 📝 **Consistent Output**: Objective, concise descriptions without redundant phrases
- ⚡ **Fast & Reliable**: Request timeouts, streaming downloads, and comprehensive error handling

## How It Works

1. Send a POST request with an image URL
2. The function fetches and analyzes the image using Vertex AI
3. Returns a concise, descriptive alt text following accessibility best practices

The AI is specifically prompted to:
- Describe images objectively without interpretation
- Transcribe any text present in images
- Identify logos and company names
- Prioritize important information
- Avoid redundant phrases like "An image of..."

## Prerequisites

- Google Cloud Platform account
- Vertex AI API enabled
- Python 3.9+
- Google Cloud SDK (for deployment)

## Setup

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd alt_text_api
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy the example environment file and add your credentials:

```bash
cp .env.example .env
```

Edit `.env` with your values:

```env
# Google Cloud / Vertex AI Configuration
PROJECT_ID=your-gcp-project-id
LOCATION=us-central1
MODEL_NAME=gemini-2.5-flash

# CORS Configuration (optional - defaults to localhost:3000)
# ALLOWED_ORIGIN=https://your-project.sanity.studio
```

**⚠️ Important**: Never commit your `.env` file to git. It's already in `.gitignore`.

### 4. Deploy to Google Cloud Functions

**Development Deployment** (allows unauthenticated access):

```bash
gcloud functions deploy generate-alt-text \
  --gen2 \
  --runtime python311 \
  --trigger-http \
  --allow-unauthenticated \
  --entry-point generate_alt_text \
  --region us-central1 \
  --set-env-vars PROJECT_ID=your-project-id,LOCATION=us-central1,ALLOWED_ORIGIN=http://localhost:3000
```

**Production Deployment** (requires authentication - see Production Checklist):

```bash
gcloud functions deploy generate-alt-text \
  --gen2 \
  --runtime python311 \
  --trigger-http \
  --no-allow-unauthenticated \
  --entry-point generate_alt_text \
  --region us-central1 \
  --max-instances 100 \
  --memory 512MB \
  --timeout 30s \
  --set-env-vars PROJECT_ID=your-project-id,LOCATION=us-central1,ALLOWED_ORIGIN=https://yourdomain.com
```

> **Note**: After deployment, you'll receive a function URL. Keep this secure and don't share it publicly if deploying without authentication.

## API Usage

### Request

**Endpoint**: `POST /generate-alt-text`

**Headers**:
```
Content-Type: application/json
```

**Body**:
```json
{
  "imageUrl": "https://example.com/image.jpg"
}
```

### Response

**Success (200)**:
```json
{
  "altText": "A brown leather armchair sits in the corner of a well-lit library, next to a small wooden table with a stack of books."
}
```

**Error (400)**:
```json
{
  "error": "Missing 'imageUrl' in request body."
}
```

**Error (500)**:
```json
{
  "error": "Error message details"
}
```

## Local Development

Run the function locally using Functions Framework:

```bash
functions-framework --target=generate_alt_text --debug
```

The function will be available at `http://localhost:8080`

### Test with curl

```bash
curl -X POST http://localhost:8080 \
  -H "Content-Type: application/json" \
  -d '{"imageUrl": "https://example.com/your-image.jpg"}'
```

## Integration Examples

### Sanity Studio

Use this API as a custom action in your Sanity schema:

```javascript
// In your image field configuration
{
  name: 'image',
  type: 'image',
  options: {
    hotspot: true,
    metadata: ['blurhash', 'lqip']
  },
  fields: [
    {
      name: 'alt',
      type: 'string',
      title: 'Alternative text',
      description: 'Important for SEO and accessibility.',
      validation: Rule => Rule.required()
    }
  ]
}
```

### JavaScript/TypeScript

```typescript
async function generateAltText(imageUrl: string): Promise<string> {
  const response = await fetch('https://your-function-url/generate-alt-text', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ imageUrl }),
  });
  
  const data = await response.json();
  return data.altText;
}
```

## Project Structure

```
alt_text_api/
├── main.py              # Cloud Function entry point with security features
├── requirements.txt     # Python dependencies
├── .env                 # Local environment variables (not committed)
├── .env.example         # Environment template for contributors
├── .gitignore          # Git ignore rules (includes .env)
└── README.md           # This file
```

## Security Features

This API implements multiple layers of security to protect against common vulnerabilities:

### 🛡️ SSRF (Server-Side Request Forgery) Protection

**Problem**: Attackers could exploit the image URL parameter to access internal networks or cloud metadata endpoints.

**Solution**: Comprehensive URL validation that blocks:
- Private IPv4 ranges: `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`
- Private IPv6 ranges: `fc00::/7`, `fd00::/8`, `fe80::/10`
- Localhost variants: `127.0.0.1`, `::1`, `0.0.0.0`
- Cloud metadata endpoints: `169.254.169.254` (AWS, GCP, Azure)
- Non-HTTP(S) schemes: `file://`, `ftp://`, etc.

### ⏱️ Denial of Service (DoS) Protection

**Problem**: Large files or slow responses could cause timeouts, memory exhaustion, or excessive costs.

**Solution**:
- **10-second timeout** on all HTTP requests
- **10MB file size limit** enforced during streaming download
- **Chunked downloads** (8KB chunks) to prevent memory overflow
- Early termination if Content-Length exceeds limit

### 📄 Content Type Validation

**Problem**: Malicious files disguised as images could be sent to Vertex AI.

**Solution**: Validates the `Content-Type` header to ensure only `image/*` MIME types are processed.

### 🔐 Environment Variable Security

**Problem**: Hardcoded credentials in source code can be exposed in version control.

**Solution**:
- All sensitive values loaded from environment variables
- `.env` file excluded from git via `.gitignore`
- Runtime validation ensures `PROJECT_ID` is set before initialization
- `.env.example` provides template without secrets

### 🚨 Error Handling & Information Disclosure

**Problem**: Verbose error messages can leak sensitive system information.

**Solution**:
- Generic error messages returned to clients
- Detailed errors logged server-side only
- Consistent JSON error response format
- Appropriate HTTP status codes (400, 413, 504, etc.)

### 🌐 CORS Configuration

**Problem**: Unrestricted CORS allows any website to consume your API and rack up costs.

**Solution**:
- Configurable `ALLOWED_ORIGIN` via environment variable
- Defaults to `localhost:3000` for development
- Should be locked to specific domain in production

## Production Deployment

This API is **secure for development** but requires additional hardening for production use:

### ✅ Current Security Status

- ✅ No hardcoded credentials
- ✅ SSRF protection
- ✅ DoS protection (timeouts, size limits)
- ✅ Input validation
- ✅ Content type validation
- ✅ Secure error handling
- ✅ Environment variable management

### 🚀 Production Checklist

Before deploying to production, implement these additional security measures:

#### 1. **Authentication** (Critical)

Add API key or JWT token validation to prevent unauthorized access:

```python
def verify_auth(request):
    """Verify API key from header."""
    api_key = request.headers.get('X-API-Key')
    expected_key = os.getenv('API_KEY')
    
    if not api_key or api_key != expected_key:
        return False
    return True

# In generate_alt_text function:
if not verify_auth(request):
    return ({"error": "Unauthorized"}, 401, CORS_HEADERS)
```

**Why**: Without authentication, anyone with your function URL can use it, potentially costing you money.

**Options**:
- API Keys (simplest)
- JWT tokens (for user-based quotas)
- Google Cloud IAM authentication
- OAuth 2.0 for third-party integrations

#### 2. **Rate Limiting** (Critical)

Prevent abuse and control costs by limiting requests per IP/user:

**Options**:
- **Cloud Functions Quotas**: Set max invocations per minute in GCP Console
- **API Gateway**: Use Google Cloud API Gateway with rate limiting
- **Redis-based**: Implement custom rate limiting with Redis/Memorystore
- **Third-party**: Use services like Cloud Armor or Cloudflare

```python
# Example using Redis (pseudocode)
from redis import Redis
redis = Redis(...)

def check_rate_limit(ip_address):
    key = f"ratelimit:{ip_address}"
    requests = redis.incr(key)
    if requests == 1:
        redis.expire(key, 60)  # 60 second window
    return requests <= 10  # Max 10 requests per minute
```

#### 3. **Update CORS for Production**

Lock down the allowed origin to your specific domain:

```bash
# Set in Cloud Functions environment variables
ALLOWED_ORIGIN=https://your-domain.com
```

**Never use** `*` or `localhost` origins in production.

#### 4. **Cost Management**

Monitor and control Vertex AI spending:

- **Budget Alerts**: Set up billing alerts in GCP Console
- **Quotas**: Configure Vertex AI quotas to limit daily spending
- **Logging**: Enable detailed Cloud Logging for audit trails
- **Monitoring**: Set up Cloud Monitoring dashboards for:
  - Request count
  - Error rates
  - Latency
  - Estimated costs

#### 5. **Enhanced Logging & Monitoring**

```python
import logging
from google.cloud import logging as cloud_logging

# Initialize Cloud Logging
client = cloud_logging.Client()
client.setup_logging()

# Log all requests with structured data
logging.info("Alt text generated", extra={
    "image_url": image_url,
    "response_length": len(alt_text),
    "execution_time": execution_time,
    "user_id": user_id  # If using authentication
})
```

#### 6. **Infrastructure Hardening**

Deploy with secure settings:

```bash
gcloud functions deploy generate-alt-text \
  --runtime python311 \
  --trigger-http \
  --no-allow-unauthenticated \  # Require authentication
  --entry-point generate_alt_text \
  --region us-central1 \
  --max-instances 100 \  # Prevent runaway costs
  --memory 512MB \
  --timeout 30s \
  --set-env-vars PROJECT_ID=your-project-id,LOCATION=us-central1 \
  --ingress-settings internal-and-gclb  # Restrict to Load Balancer only
```

#### 7. **DNS Rebinding Protection** (Advanced)

For maximum security, resolve the hostname and validate the IP before making requests:

```python
import socket

def resolve_and_validate(hostname):
    """Resolve hostname and check if IP is safe."""
    try:
        ip = socket.gethostbyname(hostname)
        # Check if IP is in blocked ranges
        # (convert to ipaddress.IPv4Address and check)
        return is_ip_safe(ip)
    except socket.gaierror:
        return False
```

### 🔒 Production Environment Variables

```env
# Required
PROJECT_ID=your-gcp-project-id
API_KEY=your-secret-api-key-here

# Optional (with secure defaults)
LOCATION=us-central1
MODEL_NAME=gemini-2.5-flash
ALLOWED_ORIGIN=https://yourdomain.com
MAX_IMAGE_SIZE_MB=10
REQUEST_TIMEOUT=10
```

### 📊 Monitoring Dashboard

Track these metrics in production:

- **Request Volume**: Requests per minute/hour/day
- **Error Rate**: 4xx and 5xx response percentages
- **Latency**: P50, P95, P99 response times
- **Cost**: Vertex AI API calls and data transfer
- **Security Events**: Rejected URLs, rate limit hits, auth failures

## Security Considerations

- ⚠️ The `.env` file contains sensitive credentials and should **never** be committed to version control
- 🔒 Update `CORS_HEADERS` in production to restrict origins to your actual domain
- 🔐 Consider implementing authentication for production deployments
- 💰 Monitor Vertex AI usage to manage costs

## Dependencies

- `functions-framework==3.*` - Google Cloud Functions runtime environment
- `google-cloud-aiplatform>=1.50.0` - Vertex AI client library for Gemini models
- `requests==2.*` - HTTP library for fetching images from URLs
- `python-dotenv==1.*` - Environment variable management from `.env` files

All dependencies are pinned to major versions for stability while allowing minor updates.

## Troubleshooting

### "Module not found" errors
Ensure all dependencies are installed: 
```bash
pip install -r requirements.txt
```

### CORS errors in browser
Update the `ALLOWED_ORIGIN` environment variable to match your frontend domain:
```bash
# In .env file
ALLOWED_ORIGIN=https://your-domain.com
```

### Vertex AI authentication errors
1. Verify your `PROJECT_ID` is correct in `.env`
2. Ensure Vertex AI API is enabled in your GCP project
3. Check that your service account has Vertex AI User permissions
4. For local development, authenticate with: `gcloud auth application-default login`

### "Image too large" errors
The default limit is 10MB. Adjust if needed:
```python
# In main.py
MAX_IMAGE_SIZE_MB = 15  # Increase to 15MB
```

### Request timeout errors
Increase the timeout for slow image hosts:
```python
# In main.py
REQUEST_TIMEOUT = 20  # Increase to 20 seconds
```

### "Invalid URL" or "Access to internal networks" errors
This is a security feature to prevent SSRF attacks. Ensure your image URL:
- Uses `http://` or `https://` protocol
- Points to a public domain (not `localhost`, `127.0.0.1`, or private IPs)
- Is not a cloud metadata endpoint (`169.254.169.254`)

## Performance Optimization

For high-traffic deployments:

1. **Increase concurrent instances**:
   ```bash
   --max-instances 500
   ```

2. **Use Cloud CDN** to cache responses for identical images

3. **Implement caching layer** (Redis/Memorystore) to avoid re-processing identical URLs

4. **Regional deployment** for lower latency:
   ```bash
   --region europe-west1  # Deploy closer to users
   ```

## Cost Estimation

Approximate costs (as of January 2026):

- **Cloud Functions**: ~$0.40 per million requests (including compute time)
- **Vertex AI (Gemini 2.5 Flash)**: ~$0.075 per 1K images analyzed
- **Data Transfer**: Minimal (< $0.01 per GB)

**Example**: Processing 10,000 images/month ≈ $4.75/month

Set up budget alerts to monitor actual usage.

## Roadmap

Potential future enhancements:

- [ ] Batch processing support for multiple images
- [ ] Webhook support for asynchronous processing
- [ ] Multi-language alt text generation
- [ ] Custom prompt templates per request
- [ ] Image analysis caching layer
- [ ] GraphQL API option
- [ ] Docker containerization option

## Contributing

Contributions are welcome! Please follow these guidelines:

1. **Fork** the repository
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Test locally** with your `.env` configuration
4. **Commit changes**: `git commit -m 'Add amazing feature'`
5. **Push to branch**: `git push origin feature/amazing-feature`
6. **Open a Pull Request**

Please ensure:
- Code follows existing style
- Security best practices are maintained
- README is updated if needed
- No sensitive data in commits

## License

MIT License - feel free to use this in your projects!

## Support

- **Issues**: Open an issue on GitHub
- **Questions**: Use GitHub Discussions
- **Security Issues**: Report privately to [your-email@example.com]

## Acknowledgments

- Built with [Google Cloud Functions](https://cloud.google.com/functions)
- Powered by [Google Vertex AI](https://cloud.google.com/vertex-ai) and Gemini models
- Inspired by web accessibility standards from [W3C WAI](https://www.w3.org/WAI/)

---

**Made with ❤️ for web accessibility**
