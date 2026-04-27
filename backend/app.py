"""FastAPI entry point. Registers all routers, initializes DB, starts scheduler."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from dotenv import load_dotenv
import logging

load_dotenv(Path(__file__).resolve().parent / ".env")

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
from db import init_db
init_db()

# Start background scheduler
from scheduler import start_scheduler
start_scheduler(interval_hours=6)

# 注册路由
from routes.events import router as events_router
from routes.gen3d import router as gen3d_router
from agent.routes import router as agent_router
from routes.vision import router as vision_router
from routes.topics import router as topics_router

app.include_router(events_router)
app.include_router(gen3d_router)
app.include_router(agent_router)
app.include_router(vision_router)
app.include_router(topics_router)
