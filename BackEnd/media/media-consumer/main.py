from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Media Consumer API",
    description="Media Consumer 서비스 API",
    version="1.0.0"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Media Consumer API is running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.get("/consumer/health")
async def consumer_health_check():
    return {"status": "healthy"}