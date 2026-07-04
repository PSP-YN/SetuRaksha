"""
SetuRaksha Backend API
======================
FastAPI application for digital identity risk propagation and monitoring.
"""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import routers
from api.routers import identity, alerts, auth
from middleware.security import security_headers_middleware, rate_limit_middleware
from graph_db.neo4j_client import Neo4jClient
from utils.logger import logger, log_request
from utils.sentry import init_sentry
from utils.cache import cache
from utils.metrics import get_metrics

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("🚀 SetuRaksha API starting up...")
    
    # Initialize Sentry for error tracking
    if init_sentry():
        logger.info("✅ Sentry initialized successfully")
    else:
        logger.info("ℹ️  Sentry not configured (no DSN provided)")
    
    # Initialize Neo4j connection
    neo4j_client = Neo4jClient()
    if neo4j_client.connect():
        app.state.neo4j_client = neo4j_client
        logger.info("✅ Neo4j connected successfully")
    else:
        logger.warning("⚠️  Neo4j connection failed - running without database")
        app.state.neo4j_client = None
    
    # Initialize Redis cache
    app.state.cache = cache
    if cache.enabled:
        logger.info("✅ Redis cache initialized")
    else:
        logger.info("ℹ️  Redis cache disabled")
    
    yield
    
    # Shutdown
    logger.info("🛑 SetuRaksha API shutting down...")
    if app.state.neo4j_client:
        app.state.neo4j_client.disconnect()

app = FastAPI(
    title="SetuRaksha API",
    description="Digital Identity Risk-Propagation Engine for India's Digital Infrastructure",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:3001").split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["*"],
)

# Security headers middleware
app.middleware("http")(security_headers_middleware)

# Rate limiting middleware
app.middleware("http")(rate_limit_middleware)

# Request/response logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests and responses."""
    import time
    start_time = time.time()
    
    response = await call_next(request)
    
    duration_ms = (time.time() - start_time) * 1000
    log_request(request.method, request.url.path, response.status_code, duration_ms)
    
    return response

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "setu-raksha-api",
        "version": "1.0.0"
    }

# Prometheus metrics endpoint
@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    return get_metrics()

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "SetuRaksha API",
        "description": "Digital Identity Risk-Propagation Engine",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

# Include routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(identity.router, prefix="/api/v1/identity", tags=["Identity"])
app.include_router(alerts.router, prefix="/api/v1/alerts", tags=["Alerts"])

if __name__ == "__main__":
    import uvicorn
    import ssl
    
    # SSL context for HTTPS
    ssl_context = None
    if os.getenv("SSL_ENABLED", "false").lower() == "true":
        ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ssl_context.load_cert_chain(
            certfile=os.getenv("SSL_CERT_PATH", "./certs/server.crt"),
            keyfile=os.getenv("SSL_KEY_PATH", "./certs/server.key")
        )
    
    uvicorn.run(
        "main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", 8000)),
        reload=True,
        ssl=ssl_context
    )
