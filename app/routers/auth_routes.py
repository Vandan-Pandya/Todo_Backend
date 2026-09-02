from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr


from app.database import get_db
from app import models
from app.auth import hash_password, check_password, create_token, get_current_user 
from app.schemas import UserProfileResponse , UserCreate , ForgotPasswordRequest
from app.models import User

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.get("/me", response_model=UserProfileResponse)
def get_user_profile(
    current_user: User = Depends(get_current_user)
):

   # Returns the username, email, and metadata of the currently logged-in user.
   
    return current_user


# --- Endpoints ---

@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    clean_username = user_data.username.strip()
    clean_email = user_data.email.strip()

    existing_user = db.query(models.User).filter(
        (models.User.username == clean_username) | (models.User.email == clean_email)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Username or email already registered"
        )

    new_user = models.User(
        username=clean_username,
        email=clean_email,
        password=hash_password(user_data.password)
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "User registered successfully", "user_id": new_user.id}


@router.post("/login")
def login(
    form_data: OAuth2PasswordRequestForm = Depends(), 
    db: Session = Depends(get_db)
):
    clean_input = form_data.username.strip()

    user = db.query(models.User).filter(
        (models.User.username == clean_input) | (models.User.email == clean_input)
    ).first()

    if not user or not check_password(form_data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_token(user.id)
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me")
def get_me(current_user: models.User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email
    }

@router.post("/forgot-password")
def reset_password_direct(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    clean_email = payload.email.strip().lower()
    
    # --- DEBUG PRINTS ---
    print(f"[DEBUG] Searching for email: '{clean_email}'")
    existing_users = db.query(User.id, User.email, User.username).all()
    print(f"[DEBUG] Existing users in DB: {existing_users}")
    # --------------------

    user = db.query(User).filter(User.email == clean_email).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found with this email"
        )
    
    print(f"[DEBUG] Found user: ID={user.id}, Email='{user.email}', Username='{user.username}'")

    if len(payload.new_password.strip()) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 6 characters long"
        )

    user.hashed_password = hash_password(payload.new_password)
    db.commit()

    return {"message": "Password updated successfully"}
