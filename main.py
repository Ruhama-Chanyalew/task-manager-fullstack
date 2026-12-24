from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, List
from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from fastapi.middleware.cors import CORSMiddleware

# Database Setup (SQLite file: tasks.db)
SQLALCHEMY_DATABASE_URL = "sqlite:///./tasks.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# SQLAlchemy Table Model
class TaskDB(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description = Column(String, nullable=True)
    category = Column(String, default="General")
    is_completed = Column(Boolean, default=False)

Base.metadata.create_all(bind=engine)

# Dependency to get DB session per request
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

app = FastAPI(title="Task Manager API")

# Pydantic Schemas
class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    category: str = "General"

class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    category: str
    is_completed: bool
    class Config:
        from_attributes = True

@app.get("/tasks", response_model=List[TaskResponse])
def get_tasks(db: Session = Depends(get_db)):
    return db.query(TaskDB).all()

@app.post("/tasks", response_model=TaskResponse)
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    db_task = TaskDB(title=task.title, description=task.description, category=task.category)
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allows any frontend to connect
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 1. Task Data Model
class Task(BaseModel):
    id: Optional[int] = None
    title: str
    description: Optional[str] = None
    category: str = "General"
    is_completed: bool = False

# Model for updating tasks (all fields optional)
class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    is_completed: Optional[bool] = None

# In-memory database
tasks_db: List[Task] = [
    Task(id=1, title="Learn FastAPI", description="Set up first API endpoints", category="Study", is_completed=True),
    Task(id=2, title="Build JavaScript Frontend", description="Connect to backend API", category="Coding", is_completed=False),
]

@app.get("/")
def read_root():
    return {"message": "Welcome to the Task Manager API!"}

# GET all tasks
@app.get("/tasks", response_model=List[Task])
def get_all_tasks():
    return tasks_db

# POST a new task
@app.post("/tasks", response_model=Task)
def create_task(task: Task):
    new_id = max([t.id for t in tasks_db], default=0) + 1
    task.id = new_id
    tasks_db.append(task)
    return task

# PUT: Update an existing task by ID (Day 3)
@app.put("/tasks/{task_id}", response_model=Task)
def update_task(task_id: int, updated_data: TaskUpdate):
    for task in tasks_db:
        if task.id == task_id:
            # Update only fields that were provided
            if updated_data.title is not None:
                task.title = updated_data.title
            if updated_data.description is not None:
                task.description = updated_data.description
            if updated_data.category is not None:
                task.category = updated_data.category
            if updated_data.is_completed is not None:
                task.is_completed = updated_data.is_completed
            return task
    raise HTTPException(status_code=404, detail=f"Task with ID {task_id} not found")

# DELETE: Remove a task by ID (Day 3)
@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    for index, task in enumerate(tasks_db):
        if task.id == task_id:
            deleted_task = tasks_db.pop(index)
            return {"message": f"Task '{deleted_task.title}' successfully deleted", "id": task_id}
    raise HTTPException(status_code=404, detail=f"Task with ID {task_id} not found")