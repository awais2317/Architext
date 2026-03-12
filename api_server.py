# api_server.py
import os
import sys
import json
import logging
from pathlib import Path
import base64
from io import BytesIO
from PIL import Image, ImageDraw
import uvicorn
from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Global model instance
trainer = None

# Initialize FastAPI app
app = FastAPI(title="Floor Plan Generator API")

# Add CORS to allow requests from any origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Mock JSON generation function for when OpenAI API is unavailable
def mock_json(prompt_text):
    """Generate a mock JSON when OpenAI API is unavailable"""
    logger.info("Using mock JSON generation")
    default_json = {
        "LivingRoom": {
            "num": 1,
            "rooms": [
                {
                    "name": "Living Room",
                    "link": [["Kitchen"]],
                    "location": "center",
                    "size": "L"
                }
            ]
        },
        "Kitchen": {
            "num": 1,
            "rooms": [
                {
                    "name": "Kitchen",
                    "link": [["Living Room"]],
                    "location": "north",
                    "size": "M"
                }
            ]
        },
        "Bathroom": {
            "num": 1,
            "rooms": [
                {
                    "name": "Bathroom",
                    "link": [[]],
                    "location": "east",
                    "size": "S"
                }
            ]
        },
        "MasterRoom": {
            "num": 1,
            "rooms": [
                {
                    "name": "Master Bedroom",
                    "link": [[]],
                    "location": "south",
                    "size": "M"
                }
            ]
        }
    }

    # Add any rooms mentioned in the prompt
    if "balcony" in prompt_text.lower():
        default_json["Balcony"] = {
            "num": 1,
            "rooms": [
                {
                    "name": "Balcony",
                    "link": [[]],
                    "location": "east",
                    "size": "S"
                }
            ]
        }

    return json.dumps(default_json, indent=2)


@app.get("/")
def read_root():
    return {"message": "Floor Plan Generator API is running"}


@app.post("/generate/")
async def generate_floor_plan(
        mask: UploadFile = File(...),
        prompt: str = Form(...),
        repredict: bool = Form(False)
):
    try:
        logger.info(f"Received generation request with prompt: {prompt[:50]}...")

        # Read the mask image
        contents = await mask.read()
        mask_image = Image.open(BytesIO(contents))

        # Save mask for processing
        mask_path = "api_mask.png"
        mask_image.save(mask_path)
        logger.info(f"Saved mask to {mask_path}")

        # Convert to grayscale first
        gray_image = mask_image.convert("L")

        # Create a binary image - white background, black lines
        threshold = 128
        binary_image = gray_image.point(lambda x: 0 if x < threshold else 255, '1')

        # Create a filled version using a simpler approach
        # Just invert the binary image, assuming the mask is an outline
        filled_image = Image.new("L", binary_image.size, 0)
        for y in range(binary_image.height):
            for x in range(binary_image.width):
                if binary_image.getpixel((x, y)) == 0:  # if it's a black pixel (outline)
                    filled_image.putpixel((x, y), 255)  # make it white in the filled image

        # Resize to 64x64 for the model
        processed_mask = filled_image.resize((64, 64), Image.Resampling.BOX)
        processed_mask.save("processed_mask.png")
        logger.info("Processed and saved binary mask")

        # Generate JSON
        try:
            # Try to use prompt2json if available
            from prompt2json import prompt2json
            try:
                json_text, _ = prompt2json(prompt)
                logger.info("Successfully used OpenAI API for JSON generation")
            except Exception as e:
                logger.error(f"OpenAI API error: {e}")
                logger.info("Falling back to mock JSON")
                json_text = mock_json(prompt)
        except ImportError:
            # If import fails, use mock JSON
            logger.warning("prompt2json module not found, using mock JSON")
            json_text = mock_json(prompt)

        logger.info(f"JSON: {json_text[:100]}...")

        # Save JSON for debugging
        with open("latest_json.json", "w") as f:
            f.write(json_text)

        # Initialize model if needed
        global trainer
        if trainer is None:
            logger.info("Initializing model...")
            from predict import predict_prepare
            trainer = predict_prepare()
            logger.info("Model initialized successfully")

        # Generate floor plan
        logger.info("Generating floor plan...")
        floor_plan = trainer.predict(processed_mask, json_text, repredict=repredict)

        # Save for debugging
        floor_plan.save("latest_floor_plan.png")
        logger.info("Floor plan generated and saved")

        # Convert to base64 for response
        buffered = BytesIO()
        floor_plan.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode()

        return {
            "success": True,
            "image": img_str
        }

    except Exception as e:
        logger.error(f"Error in generate_floor_plan: {e}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    print(f"Starting API server on port {args.port}")
    uvicorn.run("api_server:app", host="0.0.0.0", port=args.port)