from pydantic import BaseModel, EmailStr, ConfigDict , field_validator
from typing import Optional , List , Literal
from datetime import datetime , date 

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    priority: Optional[str] = "Medium"
    category: Optional[str] = "Others"
    due_time: Optional[datetime] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = None 
    description: Optional[str] = None
    priority: Optional[str] = None
    category: Optional[str] = None
    due_time: Optional[datetime] = None
    is_completed: Optional[bool] = None

class TaskResponse(BaseModel):
    id: int
    user_id: int
    title: str 
    description: Optional[str] = None
    priority: str
    due_time: Optional[datetime] = None
    category: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    is_completed: bool 

    model_config = ConfigDict(from_attributes=True)

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

UserSignUpInput = UserCreate

class UserLogin(BaseModel):
    email: EmailStr
    password: str

UserLoginInput = UserLogin

class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class NotTodoCreate(BaseModel):
    description : str

class NotTodoUpdate(BaseModel):
    desription : Optional[str] = None

class NotTodoResponse(BaseModel):
    id: int
    user_id: int
    description : str 
    created_at: datetime
    updated_at: Optional[datetime] = None
 
    model_config = ConfigDict(from_attributes=True)

class AuthResponse(BaseModel):
    user: UserResponse
    access_token: str
    token_type: str = "bearer"

class RolloverActionRequest(BaseModel):
    task_ids: List[int]
    target_date: Optional[date] = None

class UserProfileResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class NotToDoTaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[str] = None
    is_completed: bool
    due_time: Optional[datetime] = None

    class Config:
        from_attributes = True

class ForgotPasswordRequest(BaseModel):
    email: EmailStr
    new_password: str



class FeedbackCreate(BaseModel):
    feedback_type: Literal["problem", "suggestion"]
    message: str

    @field_validator("message")
    def message_not_empty(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty")
        return cleaned

class FeedbackResponse(BaseModel):
    id: int
    user_id: int
    feedback_type: str
    message: str
    created_at: datetime

    class Config:
        from_attributes = True