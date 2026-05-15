"""
FastAPI Backend for Smart Transjakarta Route Optimization System
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import sys
from pathlib import Path

# Add utils to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.route_optimizer import (
    load_models, get_route_recommendations,
    get_weather_data
)

# Initialize FastAPI
app = FastAPI(
    title="Smart Transjakarta Route Optimizer API",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Models
models = None

class RouteRequest(BaseModel):
    source: str
    target: str
    hour: int = 8

class RouteRecommendation(BaseModel):
    rank: int
    path: List[str]
    num_stops: int
    travel_time: float
    distance: float
    crowding: str
    status: str

class RouteResponse(BaseModel):
    source: str
    target: str
    hour: int
    recommendations: List[RouteRecommendation]

@app.on_event("startup")
async def startup():
    global models
    try:
        models = load_models()
    except Exception as e:
        print(f"Warning: Models not loaded: {e}")
        models = None

@app.get("/")
async def root():
    return {"message": "Smart Transjakarta API", "version": "1.0.0"}

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "models_loaded": models is not None,
        "version": "1.0.0"
    }

@app.get("/weather")
async def get_weather():
    weather = get_weather_data(simulate=True)
    return weather

@app.post("/predict-route", response_model=RouteResponse)
async def predict_route(request: RouteRequest):
    if models is None:
        raise HTTPException(status_code=503, detail="Models not loaded")
    
    if request.source == request.target:
        raise HTTPException(status_code=400, detail="Source and target must be different")
    
    if request.source not in models['graph']:
        raise HTTPException(status_code=400, detail=f"Source '{request.source}' not found")
    
    if request.target not in models['graph']:
        raise HTTPException(status_code=400, detail=f"Target '{request.target}' not found")
    
    try:
        recommendations = get_route_recommendations(
            models, request.source, request.target, request.hour
        )
        
        if not recommendations:
            raise HTTPException(status_code=404, detail="No route found")
        
        recommendations_response = [
            RouteRecommendation(
                rank=r['rank'],
                path=r['path'],
                num_stops=r['num_stops'],
                travel_time=r['travel_time'],
                distance=r['distance'],
                crowding=r['crowding'],
                status=r['status']
            )
            for r in recommendations
        ]
        
        return RouteResponse(
            source=request.source,
            target=request.target,
            hour=request.hour,
            recommendations=recommendations_response
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

@app.get("/stops")
async def list_stops():
    if models is None:
        raise HTTPException(status_code=503, detail="Models not loaded")
    
    stops = sorted(list(models['graph'].nodes()))
    return {"total": len(stops), "stops": stops}

@app.get("/system-info")
async def system_info():
    if models is None:
        return {"status": "Models not loaded"}
    
    return {
        "system": "Smart Transjakarta Route Optimizer",
        "version": "1.0.0",
        "total_stops": len(models['graph'].nodes()),
        "total_routes": len(models['graph'].edges())
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
