# app/routers/not_todo_routes.py
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import NotTodo, User
from app.schemas import NotTodoCreate, NotTodoResponse, NotTodoUpdate
from app.auth import get_current_user

router = APIRouter(
    prefix="/not-todos",
    tags=["Not To Do"]
)

# 1. Create a new Not-To-Do habit
@router.post("", response_model=NotTodoResponse, status_code=status.HTTP_201_CREATED)
def create_not_todo(
    item: NotTodoCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_item = NotTodo(
        user_id=current_user.id,
        description=item.description,
    )
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    return new_item


# 2. Get all Not-To-Do habits for current user
@router.get("", response_model=list[NotTodoResponse])
def get_all_not_todos(
    is_failed: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(NotTodo).filter(NotTodo.user_id == current_user.id)
    if is_failed is not None:
        query = query.filter(NotTodo.is_failed == is_failed)
    return query.order_by(NotTodo.created_at.desc()).all()


# 3. Update habit details
@router.patch("/{not_todo_id}", response_model=NotTodoResponse)
def update_not_todo(
    not_todo_id: int,
    item_update: NotTodoUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    item = db.query(NotTodo).filter(
        NotTodo.id == not_todo_id, 
        NotTodo.user_id == current_user.id
    ).first()

    if not item:
        raise HTTPException(status_code=404, detail="Not-To-Do item not found")

    update_data = item_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(item, key, value)

    db.commit()
    db.refresh(item)
    return item


# 4. Toggle failed / avoided status
@router.patch("/{not_todo_id}/toggle-status", response_model=NotTodoResponse)
def toggle_not_todo_status(
    not_todo_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    item = db.query(NotTodo).filter(
        NotTodo.id == not_todo_id, 
        NotTodo.user_id == current_user.id
    ).first()

    if not item:
        raise HTTPException(status_code=404, detail="Not-To-Do item not found")

    item.is_failed = not item.is_failed
    db.commit()
    db.refresh(item)
    return item


# 5. Delete an item
@router.delete("/{not_todo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_not_todo(
    not_todo_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    item = db.query(NotTodo).filter(
        NotTodo.id == not_todo_id, 
        NotTodo.user_id == current_user.id
    ).first()

    if not item:
        raise HTTPException(status_code=404, detail="Not-To-Do item not found")

    db.delete(item)
    db.commit()
    return None