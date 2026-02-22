import uvicorn
from fastapi import FastAPI

from routes import router
from database import init_db

async def lifespan(app: FastAPI):
    await init_db()

    yield

app = FastAPI(
    title="My simple model Registry",
    lifespan=lifespan
)

app.include_router(router, prefix="/api/v1")

@app.get("/")
async def root():
    return {"message": "Model Registry API"}

if __name__ == "__main__":
    uvicorn.run(app, host='localhost', port=8003)