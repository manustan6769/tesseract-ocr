# Tesseract OCR Service

A simple FastAPI-based HTTP service for Tesseract OCR that can be called from n8n.

## Features

- Extract text from images via HTTP API
- Support for multiple languages
- Confidence score calculation
- Base64 image support
- Health check endpoint
- Docker container with Tesseract pre-installed

## Endpoints

### GET /health
Health check endpoint
```bash
curl http://localhost:5005/health
```

### POST /ocr
Extract text from an uploaded image
```bash
curl -X POST -F "file=@image.png" http://localhost:5005/ocr
```

Query parameters:
- `language` (optional): Tesseract language code (default: "eng")
  - Examples: "eng", "fra", "deu", "spa", "ita", "por", "rus", "jpn", "chi_sim", "chi_tra"

Response:
```json
{
  "success": true,
  "filename": "image.png",
  "text": "Extracted text from the image",
  "confidence": 95.5,
  "language": "eng"
}
```

### POST /ocr/url
Extract text from a base64 encoded image
```bash
curl -X POST -H "Content-Type: application/json" \
  -d '{"data":"iVBORw0KGgoAAAANS...","language":"eng"}' \
  http://localhost:5005/ocr/url
```

Response:
```json
{
  "success": true,
  "text": "Extracted text",
  "language": "eng"
}
```

## Setup Instructions

### 1. Build the Docker Image

```bash
cd /root/tesseract-ocr-service
docker build -t tesseract-ocr:latest .
```

### 2. Add to docker-compose

If you have an existing `docker-compose.yml`, add this service:

```yaml
tesseract-ocr:
  build:
    context: ./tesseract-ocr-service
    dockerfile: Dockerfile
  container_name: tesseract-ocr
  ports:
    - "5005:5005"
  environment:
    - PYTHONUNBUFFERED=1
  healthcheck:
    test: ["CMD", "curl", "-f", "http://localhost:5005/health"]
    interval: 30s
    timeout: 10s
    retries: 3
    start_period: 5s
```

### 3. Start the Container

```bash
docker-compose up -d tesseract-ocr
```

Or run standalone:
```bash
docker run -p 5005:5005 --name tesseract-ocr tesseract-ocr:latest
```

## Using with n8n

### Method 1: File Upload (HTTP POST with file)

In n8n, use an **HTTP Request** node:

- **Method**: POST
- **URL**: `http://tesseract-ocr:5005/ocr`
- **Send Body**: binary
- **Body**: Use "n8n Binary Data" node to pass the image file
- **Query Parameters**: 
  - Key: `language`, Value: `eng` (or other language code)

Response mapping:
```
{{ $response.body.text }}
```

### Method 2: Base64 Image

In n8n, use an **HTTP Request** node:

- **Method**: POST
- **URL**: `http://tesseract-ocr:5005/ocr/url`
- **Headers**: `Content-Type: application/json`
- **Body**: 
```json
{
  "data": "{{ $input.binary.data }}",
  "language": "eng"
}
```

### Method 3: Binary Data Through n8n

If using a webhook or file input:

```javascript
// Use Function node to convert image to base64
const fs = require('fs');
const imageBuffer = $input.binary.data;
const base64 = imageBuffer.toString('base64');
return { data: base64, language: 'eng' };
```

## Supported Languages for Tesseract

Install additional language packs by modifying the Dockerfile:

```dockerfile
RUN apt-get install -y \
    tesseract-ocr-fra \
    tesseract-ocr-deu \
    tesseract-ocr-spa \
    tesseract-ocr-jpn
```

Common language codes:
- `eng` - English
- `fra` - French
- `deu` - German
- `spa` - Spanish
- `ita` - Italian
- `por` - Portuguese
- `rus` - Russian
- `jpn` - Japanese
- `chi_sim` - Chinese (Simplified)
- `chi_tra` - Chinese (Traditional)

## Testing

Test the service locally:

```bash
# Health check
curl http://localhost:5005/health

# OCR with file
curl -X POST -F "file=@test.png" http://localhost:5005/ocr

# OCR with language
curl -X POST -F "file=@test.png" "http://localhost:5005/ocr?language=fra" http://localhost:5005/ocr

# Base64 test
curl -X POST -H "Content-Type: application/json" \
  -d '{"data":"iVBORw0KGgo...","language":"eng"}' \
  http://localhost:5005/ocr/url
```

## Network Access

When using docker-compose with a shared network, you can access this service from other containers using:
- `http://tesseract-ocr:5005` (using container name)
- `http://localhost:5005` (from host machine if ports mapped)

## Troubleshooting

### Service won't start
Check logs:
```bash
docker logs tesseract-ocr
```

### Tesseract not found
Ensure the Dockerfile properly installs tesseract-ocr and libtesseract-dev

### n8n can't reach the service
- Verify both containers are on the same Docker network
- Check firewall rules
- Use container name instead of localhost in n8n if on same network

## Performance Notes

- First OCR call may take longer as it initializes Tesseract
- Larger images take longer to process
- Consider caching results if processing the same image multiple times
- Add Celery/Redis queue for async processing if needed for production
