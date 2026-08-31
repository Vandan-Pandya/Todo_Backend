from typing import Optional , List 
from datetime import date , datetime , timezone
from fastapi import APIRouter, Depends, HTTPException, status , Query
from sqlalchemy.orm import Session
from sqlalchemy import case
from sqlalchemy.sql import func

from app.database import get_db
from app.models import Task, User
from app.schemas import TaskCreate, TaskResponse, TaskUpdate , RolloverActionRequest
from app.auth import get_current_user

router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"]
)

# Notice: Because prefix is "/tasks", @router.post("") becomes "POST /tasks"
@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    task: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_task = Task(
        user_id=current_user.id,
        title=task.title,
        description=task.description,
        priority=task.priority,
        category=task.category,
        due_time=task.due_time
    )

    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task


@router.get("", response_model=list[TaskResponse])
def get_all_tasks(
    is_completed: Optional[bool] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Task).filter(Task.user_id == current_user.id)

    if is_completed is not None:
        query = query.filter(Task.is_completed == is_completed)

    if category:
        query = query.filter(func.lower(Task.category) == category.lower())

    if search:
        query = query.filter(Task.title.ilike(f"%{search}%") | Task.description.ilike(f"%{search}%"))

    return query.order_by(Task.created_at.desc()).all()


@router.get("/pending", response_model=list[TaskResponse])
def get_pending_tasks(
    task_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    priority_order = case(
        (Task.priority == "High", 1),
        (Task.priority == "Medium", 2),
        (Task.priority == "Low", 3),
        else_=4
    )

    query = db.query(Task).filter(
        Task.user_id == current_user.id,
        Task.is_completed == False
    )

    if task_date:
        query = query.filter(func.date(Task.due_time) == task_date)

    return query.order_by(priority_order).all()

@router.get("/completed", response_model=list[TaskResponse])
def get_completed_tasks(
    task_date: Optional[date] = None,
    search: Optional[str] = Query(None, description="Search term for task title"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Task).filter(
        Task.user_id == current_user.id,
        Task.is_completed == True
    )

    # Filter tasks whose scheduled/due date matches the selected date
    if task_date:
        query = query.filter(func.date(Task.due_time) == task_date)

    return query.order_by(Task.due_time.desc()).all()

@router.patch("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int, 
    task_update: TaskUpdate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == current_user.id).first()

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    update_data = task_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(task, key, value)

    db.commit()
    db.refresh(task)
    return task


@router.patch("/{task_id}/toggle", response_model=TaskResponse)
def toggle_task_completion(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == current_user.id).first()

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    task.is_completed = not task.is_completed
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int, 
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == current_user.id).first()

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    db.delete(task)
    db.commit()
    return None

@router.get("/rollover", response_model=List[TaskResponse])
def get_rollover_tasks(
    current_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # If frontend passes the user's local date, use it; otherwise fallback to UTC today
    today = current_date or datetime.now(timezone.utc).date()

    # Find tasks that belong to the user, are unfinished, and due strictly before today
    rollover_tasks = (
        db.query(Task)
        .filter(
            Task.user_id == current_user.id,
            Task.is_completed == False,
            func.date(Task.due_time) < today
        )
        .order_by(Task.due_time.desc())
        .all()
    )

    return rollover_tasks

@router.post("/rollover", response_model=List[TaskResponse])
def execute_rollover(
    payload: RolloverActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    target = payload.target_date or datetime.now(timezone.utc).date()

    # Retrieve only the requested task IDs that belong to this user and are incomplete
    tasks_to_roll = (
        db.query(Task)
        .filter(
            Task.id.in_(payload.task_ids),
            Task.user_id == current_user.id,
            Task.is_completed == False
        )
        .all()
    )

    if not tasks_to_roll:
        return []

    # Update due_time of each task to the target day, keeping the original hour/minute
    for task in tasks_to_roll:
        if task.due_time:
            task.due_time = task.due_time.replace(
                year=target.year,
                month=target.month,
                day=target.day
            )
        else:
            task.due_time = datetime.combine(target, datetime.min.time(), tzinfo=timezone.utc)

    db.commit()

    for task in tasks_to_roll:
        db.refresh(task)

    return tasks_to_roll