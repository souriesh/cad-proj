"""Main Entry Point — CAD Forge Integrated Server.

Serves the frontend from /static and the backend API.
Usage: python app.py
"""

import sys
import os
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# Ensure the root directory is in sys.path so we can import 'app'
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import the existing backend app
try:
    from app.main import app as api_app
except ImportError as e:
    print(f"Error importing backend: {e}")
    sys.exit(1)

# Create the main wrapper app
app = FastAPI(title="CAD Forge Integrated")

# Include the API routes
# We mount the api_app under /api to avoid conflicts with static files
app.mount("/api", api_app)

# Serve static files
# We mount the static directory at /
# But we need to serve index.html for the root path
@app.get("/")
async def read_index():
    return FileResponse("static/index.html")

# Mount everything else in static/ to /
app.mount("/", StaticFiles(directory="static"), name="static")

if __name__ == "__main__":
    print("\n------------------------------------------------")
    print("🚀 CAD Forge Launching...")
    print("   Access the frontend at: http://localhost:8000")
    print("------------------------------------------------\n")
    uvicorn.run(app, host="0.0.0.0", port=8000)
