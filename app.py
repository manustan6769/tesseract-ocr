from fastapi import FastAPI, File, UploadFile, HTTPException, Request, Body
from fastapi.responses import JSONResponse
import pytesseract
from PIL import Image
import io
import logging
from typing import Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Tesseract OCR Service")

def extract_text_from_pdf(pdf_data: bytes, language: str = "eng"):
    """Extract text from PDF using pytesseract via pdf2image"""
    try:
        from pdf2image import convert_from_bytes
        
        logger.info(f"Converting PDF ({len(pdf_data)} bytes) to images...")
        
        # Convert PDF to images
        images = convert_from_bytes(pdf_data)
        
        logger.info(f"Converted PDF to {len(images)} page(s)")
        
        all_text = []
        total_confidence = []
        
        # Process each page
        for page_num, image in enumerate(images, 1):
            logger.info(f"Processing page {page_num}/{len(images)}")
            
            # Extract text
            text = pytesseract.image_to_string(image, lang=language)
            all_text.append(text)
            
            # Get confidence
            data = pytesseract.image_to_data(image, lang=language, output_type='dict')
            confidences = [int(conf) for conf in data['conf'] if int(conf) > -1]
            if confidences:
                page_confidence = sum(confidences) / len(confidences)
                total_confidence.append(page_confidence)
        
        combined_text = "\n\n--- Page Break ---\n\n".join(all_text)
        
        # Average confidence across all pages
        avg_confidence = sum(total_confidence) / len(total_confidence) if total_confidence else 0
        
        return {
            "text": combined_text.strip(),
            "confidence": round(avg_confidence, 2),
            "pages": len(images)
        }
    
    except ImportError:
        logger.error("pdf2image not installed")
        raise HTTPException(status_code=500, detail="PDF support not available. Install pdf2image.")
    except Exception as e:
        logger.error(f"PDF processing error: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Failed to process PDF: {str(e)}")

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy"}

@app.post("/debug")
async def debug_request(request: Request):
    """
    Debug endpoint to see what n8n is sending
    """
    try:
        body = await request.body()
        content_type = request.headers.get("content-type", "unknown")
        
        # Log detailed info
        debug_info = {
            "content_type": content_type,
            "body_length": len(body),
            "first_20_bytes_hex": body[:20].hex() if body else None,
            "first_50_chars": str(body[:50]) if body else None,
            "headers": dict(request.headers)
        }
        
        logger.info(f"Debug info: {debug_info}")
        
        return JSONResponse(debug_info)
    except Exception as e:
        logger.error(f"Debug Error: {str(e)}")
        return JSONResponse({"error": str(e)}, status_code=400)

@app.post("/ocr/binary")
async def extract_text_from_binary(
    request: Request,
    language: str = "eng"
):
    """
    Extract text from binary image or PDF data (for n8n and other tools sending raw binary)
    
    This endpoint accepts raw binary image or PDF data in the request body.
    n8n users should use this endpoint with "Send Binary Data" enabled.
    
    Query params:
        language: Tesseract language code (default: eng)
    
    Returns:
        JSON with extracted text and metadata
    """
    try:
        # Get raw binary data from request body
        body = await request.body()
        content_type = request.headers.get("content-type", "").lower()
        
        logger.info(f"Received {len(body)} bytes, Content-Type: {content_type}")
        
        if not body or len(body) == 0:
            raise HTTPException(status_code=400, detail="No data provided")
        
        # Check if it's a PDF
        if content_type == "application/pdf" or body.startswith(b'%PDF'):
            logger.info("Detected PDF file, converting to images...")
            result = extract_text_from_pdf(body, language)
            return JSONResponse({
                "success": True,
                "text": result["text"],
                "confidence": result["confidence"],
                "language": language,
                "pages": result.get("pages", 1)
            })
        
        # Try to handle n8n's binary format or regular binary
        image_data = body
        
        # If it's JSON with data field (n8n might encode it), try to extract
        try:
            import json
            parsed = json.loads(body)
            if isinstance(parsed, dict) and 'data' in parsed:
                import base64
                image_data = base64.b64decode(parsed['data'])
                logger.info("Extracted base64 data from JSON")
        except (json.JSONDecodeError, ValueError, KeyError, Exception):
            # Not JSON, continue with raw binary
            pass
        
        # Open image from binary data
        try:
            image = Image.open(io.BytesIO(image_data))
        except Exception as e:
            logger.error(f"Failed to open image: {str(e)}")
            # Try to find image data in the stream
            if b'\xff\xd8\xff' in body:  # JPEG magic bytes
                start = body.find(b'\xff\xd8\xff')
                image = Image.open(io.BytesIO(body[start:]))
            elif b'\x89PNG' in body:  # PNG magic bytes
                start = body.find(b'\x89PNG')
                image = Image.open(io.BytesIO(body[start:]))
            else:
                raise HTTPException(status_code=400, detail=f"Invalid image or PDF format: {str(e)}")
        
        # Extract text using Tesseract
        text = pytesseract.image_to_string(image, lang=language)
        
        # Get additional data
        data = pytesseract.image_to_data(image, lang=language, output_type='dict')
        
        # Calculate average confidence
        confidences = [int(conf) for conf in data['conf'] if int(conf) > -1]
        confidence = sum(confidences) / len(confidences) if confidences else 0
        
        logger.info(f"OCR processed image successfully with language: {language}, confidence: {confidence:.2f}, text length: {len(text)}")
        
        return JSONResponse({
            "success": True,
            "text": text.strip(),
            "confidence": round(confidence, 2),
            "language": language
        })
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"OCR Error: {str(e)}")
        raise HTTPException(status_code=400, detail=f"OCR processing failed: {str(e)}")
        
        # Extract text using Tesseract
        text = pytesseract.image_to_string(image, lang=language)
        
        # Get additional data
        data = pytesseract.image_to_data(image, lang=language, output_type='dict')
        
        # Calculate average confidence
        confidences = [int(conf) for conf in data['conf'] if int(conf) > -1]
        confidence = sum(confidences) / len(confidences) if confidences else 0
        
        logger.info(f"OCR processed image successfully with language: {language}, confidence: {confidence:.2f}")
        
        return JSONResponse({
            "success": True,
            "text": text.strip(),
            "confidence": round(confidence, 2),
            "language": language
        })
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"OCR Error: {str(e)}")
        raise HTTPException(status_code=400, detail=f"OCR processing failed: {str(e)}")

@app.post("/ocr")
async def extract_text(
    request: Request,
    language: str = "eng"
):
    """
    Extract text from image or PDF - handles multiple formats
    
    Supports:
    - Images (PNG, JPG, GIF, etc.)
    - PDF files
    - n8n file upload or raw binary
    
    Query params:
        language: Tesseract language code (default: eng)
    
    Returns:
        JSON with extracted text and metadata
    """
    try:
        content_type = request.headers.get("content-type", "").lower()
        
        logger.info(f"Processing request with content-type: {content_type}")
        
        # Try to get file from multipart form data
        if "multipart" in content_type:
            form = await request.form()
            if "file" in form:
                file = form["file"]
                contents = await file.read()
                content_type = file.content_type or "application/octet-stream"
            else:
                # Try any file field
                contents = None
                for key, value in form.items():
                    if hasattr(value, 'read'):
                        contents = await value.read()
                        content_type = getattr(value, 'content_type', 'application/octet-stream')
                        break
                if not contents:
                    raise HTTPException(status_code=400, detail="No file found in multipart form")
        else:
            # Get raw binary data
            contents = await request.body()
        
        if not contents or len(contents) == 0:
            raise HTTPException(status_code=400, detail="No data provided")
        
        # Check if it's a PDF
        if content_type == "application/pdf" or contents.startswith(b'%PDF'):
            logger.info("Detected PDF file, converting to images...")
            result = extract_text_from_pdf(contents, language)
            return JSONResponse({
                "success": True,
                "text": result["text"],
                "confidence": result["confidence"],
                "language": language,
                "pages": result.get("pages", 1)
            })
        
        # Otherwise treat as image
        # Try to open image
        try:
            image = Image.open(io.BytesIO(contents))
        except Exception as e:
            logger.error(f"Failed to open image: {str(e)}")
            # Try to find image data in the stream
            if b'\xff\xd8\xff' in contents:  # JPEG
                start = contents.find(b'\xff\xd8\xff')
                image = Image.open(io.BytesIO(contents[start:]))
            elif b'\x89PNG' in contents:  # PNG
                start = contents.find(b'\x89PNG')
                image = Image.open(io.BytesIO(contents[start:]))
            else:
                raise HTTPException(status_code=400, detail=f"Unsupported file format. Supported: PDF, PNG, JPG, GIF. Error: {str(e)}")
        
        # Extract text using Tesseract
        text = pytesseract.image_to_string(image, lang=language)
        
        # Get additional data
        data = pytesseract.image_to_data(image, lang=language, output_type='dict')
        
        # Calculate average confidence
        confidences = [int(conf) for conf in data['conf'] if int(conf) > -1]
        confidence = sum(confidences) / len(confidences) if confidences else 0
        
        logger.info(f"OCR processed image with language: {language}, confidence: {confidence:.2f}, text length: {len(text)}")
        
        return JSONResponse({
            "success": True,
            "text": text.strip(),
            "confidence": round(confidence, 2),
            "language": language
        })
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"OCR Error: {str(e)}")
        raise HTTPException(status_code=400, detail=f"OCR processing failed: {str(e)}")

@app.post("/ocr/base64")
async def extract_text_from_base64(
    image_data: dict = Body(...)
):
    """
    Extract text from base64 encoded image
    
    Request body:
    {
        "data": "base64_string_here",
        "language": "eng"  (optional, default: eng)
    }
    
    Returns:
        JSON with extracted text and metadata
    """
    try:
        if 'data' not in image_data:
            raise HTTPException(status_code=400, detail="Missing 'data' field in request body")
        
        import base64
        
        # Decode base64
        try:
            image_bytes = base64.b64decode(image_data['data'])
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid base64 data: {str(e)}")
        
        image = Image.open(io.BytesIO(image_bytes))
        
        language = image_data.get('language', 'eng')
        
        # Extract text
        text = pytesseract.image_to_string(image, lang=language)
        
        # Get additional data
        data = pytesseract.image_to_data(image, lang=language, output_type='dict')
        
        # Calculate average confidence
        confidences = [int(conf) for conf in data['conf'] if int(conf) > -1]
        confidence = sum(confidences) / len(confidences) if confidences else 0
        
        logger.info(f"OCR processed base64 image with language: {language}, confidence: {confidence:.2f}")
        
        return JSONResponse({
            "success": True,
            "text": text.strip(),
            "confidence": round(confidence, 2),
            "language": language
        })
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"OCR Error: {str(e)}")
        raise HTTPException(status_code=400, detail=f"OCR processing failed: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5005)
