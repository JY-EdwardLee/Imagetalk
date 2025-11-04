from fastapi import APIRouter

router = APIRouter()

@router.post("/ai")
def ai():
    return {"message": "AI"}