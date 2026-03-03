# Quick Start Guide for Tesseract OCR Service

## Current Status
✅ Docker image built successfully: `tesseract-ocr:latest`
✅ Container running on port 5005
✅ Health check working

## Next Steps

### Option 1: Use Standalone (Current Setup)
The service is already running! You can access it at:
```
http://localhost:5005
```

### Option 2: Add to Existing docker-compose (Recommended)

1. Copy the `tesseract-ocr-service` folder to your Docker project directory
2. Open your `docker-compose.yml` file and add this service:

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
  networks:
    - default  # Replace with your network name if different
```

3. Run:
```bash
docker-compose up -d tesseract-ocr
```

## Using in n8n

### Step 1: Add HTTP Request Node
- Drag an "HTTP Request" node into your workflow

### Step 2: Configure for File Upload
- **Method**: POST
- **URL**: `http://tesseract-ocr:5005/ocr` (or `http://localhost:5005/ocr` if accessing from host)
- **Authentication**: None
- **Send Query**: enabled
  - Key: `language`, Value: `eng`

### Step 3: Send Binary Data
In the "Body" section:
- Select "Send Binary Data"
- Use the output from a File Read node or webhook with binary data

### Step 4: Use the Response
The response will be JSON:
```json
{
  "success": true,
  "text": "Extracted text here",
  "confidence": 95.2,
  "language": "eng"
}
```

Access the text in n8n with: `{{ $response.body.text }}`

## Example n8n Flow

```
[Webhook/File Input] 
    ↓
[HTTP Request POST to http://tesseract-ocr:5005/ocr]
    ↓
[Function node to parse: $response.body.text]
    ↓
[Your next step...]
```

## API Testing Examples

### Test Health Check
```bash
curl http://localhost:5005/health
```

### Test with Image File
```bash
curl -X POST -F "file=@/path/to/image.png" http://localhost:5005/ocr
```

### Test with Different Language
```bash
curl -X POST -F "file=@/path/to/image.png" "http://localhost:5005/ocr?language=fra"
```

### Test with Base64 (from n8n)
```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"data":"base64_string_here","language":"eng"}' \
  http://localhost:5005/ocr/url
```

## Available Languages
- `eng` - English (installed by default)
- `fra` - French
- `deu` - German
- `spa` - Spanish
- Add more by editing the Dockerfile and running `docker build` again

## File Locations
```
/root/tesseract-ocr-service/
├── app.py                      # FastAPI application
├── requirements.txt            # Python dependencies
├── Dockerfile                  # Container definition
├── docker-compose-service.yml  # Service definition for docker-compose
└── README.md                   # Full documentation
```

## Stop the Service
```bash
docker stop tesseract-ocr
```

## Remove the Service
```bash
docker rm tesseract-ocr
```

## Rebuild the Image (after code changes)
```bash
cd /root/tesseract-ocr-service
docker build -t tesseract-ocr:latest .
docker stop tesseract-ocr
docker rm tesseract-ocr
docker run -d -p 5005:5005 --name tesseract-ocr tesseract-ocr:latest
```

## Troubleshooting

### Service won't start
```bash
docker logs tesseract-ocr
```

### Port already in use
Change port in docker command: `-p 5006:5005` (if 5005 is taken)
Then access at `http://localhost:5006`

### n8n can't reach the service
- If both containers are in docker-compose, use container name: `http://tesseract-ocr:5005`
- If n8n is external, use: `http://localhost:5005` or the server IP

### OCR returns empty text
- Ensure image has clear text
- Try adjusting image quality/size
- Check logs: `docker logs tesseract-ocr`
