"""
FastAPI Web API for Compliance Researcher.
Exposes REST endpoints to search for banking compliance information.
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
import logging

from main import search_compliance_info

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Compliance Researcher API",
    description="API for researching banking compliance information using Tavily and OpenAI",
    version="1.0.0"
)


# Request/Response Models
class ComplianceRequest(BaseModel):
    """Request model for compliance search."""
    date: str = Field(..., description="Target date in YYYY-MM-DD format", example="2024-01-01")
    topics: Optional[List[str]] = Field(
        default=None,
        description="List of compliance topics to filter for",
        example=["private banking", "AML compliance", "regulatory updates"]
    )
    max_results: Optional[int] = Field(
        default=20,
        description="Maximum number of results to return from Tavily",
        ge=1,
        le=50
    )


class ComplianceResult(BaseModel):
    """Model for individual compliance result."""
    title: str
    url: str
    content: str
    relevance_score: float = Field(..., ge=0, le=10, description="Relevance score from 0-10")
    key_points: List[str]
    date_relevant: str
    original_score: float


class ComplianceResponse(BaseModel):
    """Response model for compliance search."""
    query: str
    target_date: str
    total_results: int
    results: List[ComplianceResult]
    timestamp: str


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str
    timestamp: str


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Compliance Researcher API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", tags=["Health"], response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat()
    )


@app.post("/api/compliance", tags=["Compliance"], response_model=ComplianceResponse)
async def search_compliance_post(request: ComplianceRequest):
    """
    Search for banking compliance information (POST method).
    
    - **date**: Target date in YYYY-MM-DD format (required)
    - **topics**: Optional list of compliance topics to filter for
    - **max_results**: Maximum number of results (default: 20, max: 50)
    
    Returns filtered and scored compliance information.
    """
    try:
        logger.info(f"POST /api/compliance - Date: {request.date}, Topics: {request.topics}")
        
        results = search_compliance_info(
            target_date=request.date,
            compliance_topics=request.topics,
            max_results=request.max_results
        )
        
        return ComplianceResponse(**results)
        
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Internal server error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.get("/api/compliance", tags=["Compliance"], response_model=ComplianceResponse)
async def search_compliance_get(
    date: str = Query(..., description="Target date in YYYY-MM-DD format", example="2024-01-01"),
    topics: Optional[str] = Query(None, description="Comma-separated list of topics", example="private banking,AML compliance"),
    max_results: int = Query(20, ge=1, le=50, description="Maximum number of results")
):
    """
    Search for banking compliance information (GET method).
    
    - **date**: Target date in YYYY-MM-DD format (required)
    - **topics**: Optional comma-separated list of compliance topics
    - **max_results**: Maximum number of results (default: 20, max: 50)
    
    Returns filtered and scored compliance information.
    """
    try:
        # Parse topics from comma-separated string
        topics_list = None
        if topics:
            topics_list = [topic.strip() for topic in topics.split(",") if topic.strip()]
        
        logger.info(f"GET /api/compliance - Date: {date}, Topics: {topics_list}")
        
        results = search_compliance_info(
            target_date=date,
            compliance_topics=topics_list,
            max_results=max_results
        )
        
        return ComplianceResponse(**results)
        
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Internal server error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred"}
    )

