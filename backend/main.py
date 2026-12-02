"""
CareerTwinX - Explainable AI Digital Twin Backend Server
"""
import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.core.database import load_env_file
from app.core.settings import get_cors_origins

load_env_file()
from app.core.predictive_engine import predictive_engine
from app.core.knowledge_graph import ckg_engine

app = FastAPI(
    title="CareerTwinX Engine",
    description="Career-planning prototype API with profile simulations and skill roadmaps.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-CSRF-Token"],
)

# Include REST routes
app.include_router(router)

@app.on_event("startup")
async def startup_event():
    print("=" * 60)
    print("[CareerTwinX] AI Engine Initialized!")
    print(f"[CareerTwinX] Knowledge Graph: {len(ckg_engine.graph.nodes)} Skills, {len(ckg_engine.graph.edges)} Dependencies")
    print("[CareerTwinX] Predictive Models: Trained on generated synthetic data")
    print("=" * 60)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
