from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routes import auth, billing, signals
from .database import engine, Base

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Trading Signals SaaS", version="1.0.0")

# CORS middleware for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(billing.router)  
app.include_router(signals.router)  # Add when created

@app.get("/")
def root():
    return {"message": "Trading Signals SaaS API", "version": "1.0.0"}