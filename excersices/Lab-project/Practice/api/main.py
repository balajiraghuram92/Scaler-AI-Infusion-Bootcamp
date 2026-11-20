from fastapi import Depends, FastAPI
from sqlalchemy.orm import Session

from bots import BOTS
from core.users import get_db, list_users

app = FastAPI(title="Help Bots API")

@app.get("/api/health")
def health() -> dict[str,str]:
    return {"status": "ok"}

@app.get("/api/users")
def get_users(db:Session = Depends(get_db)) -> list[dict]:
    return list_users(db)


for bot_id,bot_router in BOTS:
    app.include_router(bot_router, prefix=f"/api/bots/{bot_id}", tags=[bot_id])