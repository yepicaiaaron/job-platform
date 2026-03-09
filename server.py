#!/usr/bin/env python3
"""
Job Platform Web Server
FastAPI-based server for the job application platform
"""

import os
import sys
import json
import asyncio
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from aggregator import JobAggregator

try:
    from fastapi import FastAPI, HTTPException, Query
    from fastapi.staticfiles import StaticFiles
    from fastapi.responses import FileResponse, JSONResponse
    from pydantic import BaseModel
except ImportError:
    print("Installing required dependencies...")
    os.system("pip install fastapi uvicorn aiohttp -q")
    from fastapi import FastAPI, HTTPException, Query
    from fastapi.staticfiles import StaticFiles
    from fastapi.responses import FileResponse, JSONResponse
    from pydantic import BaseModel

app = FastAPI(title="Aaron's Job Platform", version="1.0.0")

# Initialize job aggregator
aggregator = JobAggregator("config/platform.json")

# Data models
class ApplyRequest(BaseModel):
    notes: str = ""

class JobResponse(BaseModel):
    id: str
    title: str
    company: str
    location: str
    description: str
    url: str
    source: str
    posted_date: str
    salary_range: Optional[str]
    match_score: float
    applied: bool
    notes: str

# API Routes
@app.get("/api/jobs", response_model=List[JobResponse])
async def get_jobs(
    source: Optional[str] = Query(None, description="Filter by source"),
    min_score: Optional[float] = Query(0.0, description="Minimum match score"),
    applied: Optional[bool] = Query(None, description="Filter by applied status")
):
    """Get all jobs with optional filtering"""
    filters = {}
    if source:
        filters["source"] = source
    if min_score > 0:
        filters["min_score"] = min_score
    if applied is not None:
        filters["applied"] = applied
    
    jobs = aggregator.get_jobs(filters)
    return jobs

@app.post("/api/jobs/refresh")
async def refresh_jobs():
    """Refresh jobs from all sources"""
    try:
        await aggregator.aggregate_all()
        return {
            "status": "success",
            "message": f"Aggregated {len(aggregator.jobs)} jobs",
            "total_jobs": len(aggregator.jobs),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/jobs/{job_id}/apply")
async def mark_applied(job_id: str, request: ApplyRequest):
    """Mark a job as applied"""
    success = aggregator.mark_applied(job_id, request.notes)
    if success:
        return {"status": "success", "message": "Job marked as applied"}
    else:
        raise HTTPException(status_code=404, detail="Job not found")

@app.get("/api/jobs/export")
async def export_jobs(format: str = Query("json", description="Export format (json or csv)")):
    """Export jobs to various formats"""
    content = aggregator.export_jobs(format)
    
    if format == "json":
        return JSONResponse(
            content=json.loads(content),
            headers={
                "Content-Disposition": f"attachment; filename=jobs-{datetime.now().strftime('%Y-%m-%d')}.json"
            }
        )
    elif format == "csv":
        from fastapi.responses import PlainTextResponse
        return PlainTextResponse(
            content=content,
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=jobs-{datetime.now().strftime('%Y-%m-%d')}.csv"
            }
        )
    else:
        raise HTTPException(status_code=400, detail="Unsupported format")

@app.get("/api/stats")
async def get_stats():
    """Get platform statistics"""
    jobs = aggregator.jobs
    return {
        "total_jobs": len(jobs),
        "high_match": len([j for j in jobs if j.match_score >= 0.8]),
        "applied": len([j for j in jobs if j.applied]),
        "new_today": len([j for j in jobs if j.posted_date and datetime.now().strftime('%Y-%m-%d') in j.posted_date]),
        "sources": {
            "email": len([j for j in jobs if j.source == "email"]),
            "linkedin": len([j for j in jobs if j.source == "linkedin"]),
            "firecrawl": len([j for j in jobs if j.source == "firecrawl"])
        }
    }

@app.get("/api/config")
async def get_config():
    """Get platform configuration"""
    return aggregator.config

@app.post("/api/config")
async def update_config(config: Dict):
    """Update platform configuration"""
    aggregator.config.update(config)
    # Save to file
    with open("config/platform.json", 'w') as f:
        json.dump(aggregator.config, f, indent=2)
    return {"status": "success", "message": "Configuration updated"}

# Static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def root():
    """Serve the main application"""
    return FileResponse("static/index.html")

# Health check
@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat(),
        "jobs_loaded": len(aggregator.jobs)
    }

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 Starting Job Platform Server...")
    print("📍 URL: http://localhost:3000")
    print("📊 API Docs: http://localhost:3000/docs")
    
    # Check for required environment variables
    required_vars = ["FIRECRAWL_API_KEY", "EMAIL_PASSWORD"]
    missing = [var for var in required_vars if not os.getenv(var)]
    
    if missing:
        print(f"\n⚠️  Warning: Missing environment variables: {', '.join(missing)}")
        print("Some features may not work correctly.")
        print("\nTo set them:")
        for var in missing:
            print(f"  export {var}=your_value_here")
    
    uvicorn.run(app, host="0.0.0.0", port=3000)