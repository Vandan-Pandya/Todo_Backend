from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Feedback, User
from app.schemas import FeedbackCreate, FeedbackResponse
from app.auth import get_current_user

router = APIRouter(
    prefix="/feedback",
    tags=["Feedback & Reports"]
)

@router.post("", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
def submit_feedback(
    payload: FeedbackCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Submits a user report or suggestion. Automatically binds the logged-in user's ID.
    """
    new_entry = Feedback(
        user_id=current_user.id,
        feedback_type=payload.feedback_type.lower(),
        message=payload.message
    )

    db.add(new_entry)
    db.commit()
    db.refresh(new_entry)

    return new_entry
