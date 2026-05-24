import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from .config.settings import get_settings
from .config.database import init_db
from .middleware.logging_middleware import request_logging_middleware
from .routes.chat import router as chat_router
from .routes.services_bookings import router as services_bookings_router

settings = get_settings()

logging.basicConfig(
    level=logging.DEBUG if settings.environment == "development" else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Starting up — initialising database …")
    await init_db()

    from app.config.database import AsyncSessionLocal
    from app.services.services.catalog_service import ServicesCatalog
    async with AsyncSessionLocal() as db:
        catalog = ServicesCatalog(db)
        await catalog.seed_default_services()
        await db.commit()

    logger.info("✅ Database ready")
    logger.info(f"🤖 LLM: {settings.llm_model}  (Groq via LangChain + LangGraph)")
    logger.info(f"🌐 CORS origin: {settings.frontend_url}")
    yield
    logger.info("👋 Shutting down …")

app = FastAPI(
    title=settings.app_name,
    description="AI-powered appointment booking chatbot — LangChain + LangGraph + Groq",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.middleware("http")(request_logging_middleware)

app.include_router(chat_router)
app.include_router(services_bookings_router)

@app.get("/api/health", tags=["health"])
async def health():
    return {
        "status": "ok",
        "model": settings.llm_model,
        "provider": "Groq",
        "framework": "LangChain + LangGraph",
        "environment": settings.environment,
    }

@app.get("/auth/google", tags=["auth"])
async def google_oauth_start():
    """Start the Google OAuth2 flow — visit this URL in your browser."""
    try:
        from google_auth_oauthlib.flow import Flow
        flow = Flow.from_client_config(
            client_config={
                "web": {
                    "client_id": settings.google_client_id,
                    "client_secret": settings.google_client_secret,
                    "redirect_uris": [settings.google_redirect_uri],
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
            },
            scopes=["https://www.googleapis.com/auth/calendar"],
        )
        flow.redirect_uri = settings.google_redirect_uri
        auth_url, _ = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent",
        )
        from fastapi.responses import RedirectResponse
        return RedirectResponse(auth_url)
    except Exception as e:
        logger.error(f"Google OAuth start error: {e}")
        return {"error": str(e)}

@app.get("/auth/google/callback", tags=["auth"])
async def google_oauth_callback(code: str):
    """
    One-time OAuth2 callback to obtain the Google refresh token.
    After completing the flow, copy the printed refresh token to your .env file.
    """
    try:
        from google_auth_oauthlib.flow import Flow
        flow = Flow.from_client_config(
            client_config={
                "web": {
                    "client_id": settings.google_client_id,
                    "client_secret": settings.google_client_secret,
                    "redirect_uris": [settings.google_redirect_uri],
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
            },
            scopes=["https://www.googleapis.com/auth/calendar"],
        )
        flow.redirect_uri = settings.google_redirect_uri
        flow.fetch_token(code=code)
        refresh_token = flow.credentials.refresh_token
        logger.info(f"✅ Google refresh token obtained. Add to .env: GOOGLE_REFRESH_TOKEN={refresh_token}")
        return {
            "message": "Google Calendar connected successfully!",
            "refresh_token": refresh_token,
            "instruction": "Copy GOOGLE_REFRESH_TOKEN to your .env file and restart the server.",
        }
    except Exception as e:
        logger.error(f"Google OAuth error: {e}")
        return {"error": str(e)}