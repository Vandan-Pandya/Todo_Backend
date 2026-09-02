from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine
from app import models
from app.routers import auth_routes, task_routes, analytics , not_todo , feedback

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="To Do App API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Connect all routers
app.include_router(auth_routes.router)
app.include_router(task_routes.router)
app.include_router(analytics.router)
app.include_router(not_todo.router)
app.include_router(feedback.router)

@app.get("/")
def home():
    return {"message": "It is working !"}