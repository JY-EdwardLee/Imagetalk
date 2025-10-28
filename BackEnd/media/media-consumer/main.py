from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import threading
import logging
import sys
# consumer_script 모듈 import
import os
import sys

# 현재 디렉토리를 Python path에 추가
current_dir = os.path.dirname(os.path.abspath(__file__))
scripts_dir = os.path.join(current_dir, 'scripts')
if scripts_dir not in sys.path:
    sys.path.insert(0, scripts_dir)

try:
    import consumer_script
    print("✅ consumer_script imported successfully", flush=True)
except ImportError as e:
    consumer_script = None
    print(f"❌ consumer_script not found: {e}", flush=True)
    print(f"Looking in: {scripts_dir}", flush=True)
    if os.path.exists(scripts_dir):
        print(f"Scripts directory contents: {os.listdir(scripts_dir)}", flush=True)
    else:
        print("Scripts directory does not exist", flush=True)

# 로깅 설정 - Docker 콘솔에 출력되도록
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)  # stdout으로 직접 출력
    ]
)
logger = logging.getLogger(__name__)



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

# 컨슈머 상태 추적
consumer_thread = None
consumer_running = False

@app.on_event("startup")
async def startup_event():
    """FastAPI 시작 시 consumer_script를 백그라운드에서 실행"""
    global consumer_thread, consumer_running
    
    if consumer_script:
        def run_consumer():
            global consumer_running
            try:
                consumer_running = True
                logger.info("Starting consumer script in background...")
                print("Starting consumer script in background...", flush=True)  # 즉시 출력
                
                # consumer_script의 main 함수 실행 (또는 적절한 진입점)
                if hasattr(consumer_script, 'main'):
                    asyncio.run(consumer_script.main())
                    # if consumer_script.is_running:
                    #     logger.info("Consumer script is running")
                    #     print("Consumer script is running", flush=True)
                else:
                    # consumer_script.py의 실제 실행 로직에 맞게 수정
                    exec(open('./scripts/consumer_script.py').read())
            except Exception as e:
                logger.error(f"Consumer script error: {e}")
                print(f"Consumer script error: {e}", flush=True)
                consumer_running = False
        
        # 백그라운드 스레드에서 컨슈머 실행
        consumer_thread = threading.Thread(target=run_consumer, daemon=True)
        consumer_thread.start()
        logger.info("Consumer thread started")
        print("Consumer thread started", flush=True)

@app.on_event("shutdown")
async def shutdown_event():
    """FastAPI 종료 시 정리 작업"""
    global consumer_running
    consumer_running = False
    logger.info("Shutting down consumer...")
    print("Shutting down consumer...", flush=True)

@app.get("/consumer/health")
async def consumer_health_check():
    """컨슈머 상태 확인"""
    global consumer_running, consumer_thread
    
    status = "healthy" if consumer_running and consumer_thread and consumer_thread.is_alive() else "unhealthy"
    
    return {
        "status": status,
        "consumer_running": consumer_running,
        "thread_alive": consumer_thread.is_alive() if consumer_thread else False
    }