"""
Kriah Audio Helper API - Main Application Entry Point

This is the main FastAPI application that imports and includes all routers.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .database import init_db
from .routers import admin, ai, auth, chapters, profiles, sessions
from .schemas import ConfigResponse

# Load environment variables
load_dotenv()

app = FastAPI(
    title="Kriah Audio Helper API",
    description="""
    # Kriah Audio Recording API

    This API enables users to record and process Hebrew audio pronunciations for educational purposes.

    ## Features

    * **Authentication**: User registration, login, and profile management
    * **Chapter Management**: Access Hebrew text chapters and word data
    * **Audio Recording**: Upload individual words or full chapter recordings
    * **Audio Processing**: Automatic silence detection and word segmentation
    * **Pronunciation Scoring**: IPA-based phonetic similarity scoring
    * **Session Management**: Track and manage recording sessions

    ## Authentication

    Most endpoints require authentication via HTTP-only cookies. Use `/api/auth/login` to obtain a session token.

    ## Getting Started

    1. Register a user via `/api/auth/register`
    2. Login via `/api/auth/login` (sets auth cookie)
    3. Get available chapters via `/api/chapters`
    4. Create a recording session via `/api/sessions/create`
    5. Upload word audio files via `/api/sessions/{session_id}/upload_word`
    6. Submit your session via `/api/sessions/{session_id}/submit`

    For detailed examples and client code, see the [API Documentation](API_DOCUMENTATION.md).
    """,
    version="1.0.0",
    contact={
        "name": "Kriah Click Support",
        "email": "support@hebrewrecordings.com",
    },
    license_info={
        "name": "Proprietary",
    },
    openapi_tags=[
        {
            "name": "Authentication",
            "description": (
                "User authentication and session management endpoints. "
                "Login provides an HTTP-only cookie for subsequent requests."
            ),
        },
        {
            "name": "User Profile",
            "description": "User profile management including gender and age preferences.",
        },
        {
            "name": "Chapters",
            "description": "Access Hebrew text chapters and word data including IPA pronunciations.",
        },
        {
            "name": "Recording Sessions",
            "description": "Create and manage audio recording sessions. Upload individual words or bulk audio files.",
        },
        {
            "name": "Recording Profiles",
            "description": "Manage recording profiles for different speakers.",
        },
        {
            "name": "Admin",
            "description": "Administrative endpoints for managing users and sessions.",
        },
        {
            "name": "AI",
            "description": "AI-powered features like IPA explanation.",
        },
        {
            "name": "Configuration",
            "description": "Public configuration endpoints.",
        },
    ],
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$|^https?://.*\.hebrewrecordings\.com$|^https?://hebrewrecordings\.com$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup():
    """Initialize database on startup"""
    init_db()


# Include all routers
app.include_router(auth.router)
app.include_router(profiles.router)
app.include_router(chapters.router)
app.include_router(sessions.router)
app.include_router(admin.router)
app.include_router(ai.router)


# Configuration endpoint
@app.get(
    "/api/config",
    response_model=ConfigResponse,
    tags=["Configuration"],
    summary="Get public configuration",
    description="Get public configuration variables for the frontend, such as API keys.",
)
async def get_config():
    """Get public configuration"""
    return ConfigResponse(google_maps_api_key=os.getenv("GOOGLE_API_KEY", ""))


# Frontend SPA routing (catch-all for client-side routes)
@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    """Serve the React SPA for all non-API routes"""
    static_dir = Path(__file__).parent.parent / "static"
    requested_file = static_dir / full_path
    index_path = static_dir / "index.html"

    # If static dir doesn't exist, return 404
    if not static_dir.exists() or not index_path.exists():
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Frontend not found")

    # If the requested path is an actual file, serve it
    if requested_file.is_file():
        return FileResponse(requested_file)

    # Otherwise, serve index.html for SPA routing
    return FileResponse(index_path)
