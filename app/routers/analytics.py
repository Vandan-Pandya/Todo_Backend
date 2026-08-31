from datetime import datetime, timedelta, timezone , date 
import calendar
from typing import Optional
from fastapi import APIRouter, Depends , Query
from sqlalchemy.orm import Session
from sqlalchemy import func, case, cast, Date

from app.database import get_db
from app.models import Task, User
from app.auth import get_current_user

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"]
)

# Helper to compute date bounds for timeframe
def get_timeframe_bounds(timeframe: Optional[str], client_date: Optional[date]):
    if not timeframe or timeframe.lower() == "all":
        return None, None
    
    today = client_date or datetime.now(timezone.utc).date()
    
    if timeframe.lower() == "week":
        # Monday to Sunday of current week
        start_date = today - timedelta(days=today.weekday())
        end_date = start_date + timedelta(days=6)
        return start_date, end_date
        
    elif timeframe.lower() == "month":
        # 1st to last day of current month
        start_date = date(today.year, today.month, 1)
        _, last_day = calendar.monthrange(today.year, today.month)
        end_date = date(today.year, today.month, last_day)
        return start_date, end_date
        
    return None, None


# 1. Overall Task Summary (Filtered by Week, Month, or All)
@router.get("/summary")
def get_task_summary(
    timeframe: Optional[str] = Query("week", description="'week', 'month', or 'all'"),
    current_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    start_date, end_date = get_timeframe_bounds(timeframe, current_date)
    
    # Coalesce due_time with created_at in case due_time is null
    task_target_date = func.coalesce(
        func.date(Task.due_time),
        cast(Task.created_at, Date)
    )

    query = db.query(Task).filter(Task.user_id == current_user.id)

    if start_date and end_date:
        query = query.filter(
            task_target_date >= start_date,
            task_target_date <= end_date
        )

    total_tasks = query.count()
    completed_tasks = query.filter(Task.is_completed == True).count()
    pending_tasks = total_tasks - completed_tasks
    completion_rate = round((completed_tasks / total_tasks * 100), 2) if total_tasks > 0 else 0.0

    return {
        "timeframe": timeframe,
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "pending_tasks": pending_tasks,
        "completion_rate": completion_rate
    }


# 2. Priority Breakdown Route (Filtered by Week, Month, or All)
@router.get("/priority")
def get_priority_analytics(
    timeframe: Optional[str] = Query("week", description="'week', 'month', or 'all'"),
    current_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    start_date, end_date = get_timeframe_bounds(timeframe, current_date)

    task_target_date = func.coalesce(
        func.date(Task.due_time),
        cast(Task.created_at, Date)
    )

    query = (
        db.query(Task.priority, func.count(Task.id))
        .filter(Task.user_id == current_user.id)
    )

    if start_date and end_date:
        query = query.filter(
            task_target_date >= start_date,
            task_target_date <= end_date
        )

    priority_counts = (
        query
        .group_by(Task.priority)
        .all()
    )
    
    by_priority = {p: count for p, count in priority_counts if p is not None}

    # Ensure all three standard keys exist
    for key in ['High', 'Medium', 'Low']:
        if key not in by_priority:
            by_priority[key] = 0

    return {
        "timeframe": timeframe,
        "by_priority": by_priority
    }

# 3. Weekly Day-by-Day Breakdown Route (Current Week: Monday -> Sunday)
@router.get("/weekly")
def get_weekly_analytics(
    current_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Use client's local date if provided, otherwise UTC today
    today = current_date or datetime.now(timezone.utc).date()
    
    # Calculate Monday (start of week) and Sunday (end of week)
    start_of_week = today - timedelta(days=today.weekday())  # Monday (0)
    end_of_week = start_of_week + timedelta(days=6)          # Sunday (6)

    # Coalesce due_time with created_at in case due_time is null
    task_target_date = func.coalesce(
        func.date(Task.due_time),
        cast(Task.created_at, Date)
    ).label("scheduled_date")

    # Fetch all tasks in the current calendar week (both past and upcoming days)
    daily_stats = (
        db.query(
            task_target_date,
            func.count(Task.id).label("total"),
            func.sum(case((Task.is_completed == True, 1), else_=0)).label("completed")
        )
        .filter(
            Task.user_id == current_user.id,
            task_target_date >= start_of_week,
            task_target_date <= end_of_week
        )
        .group_by(task_target_date)
        .all()
    )

    stats_map = {
        (row.scheduled_date.isoformat() if hasattr(row.scheduled_date, "isoformat") else str(row.scheduled_date)): {
            "total": int(row.total),
            "completed": int(row.completed or 0)
        }
        for row in daily_stats
    }

    # Generate Monday through Sunday in order
    weekly_breakdown = []
    for i in range(7):
        current_day = start_of_week + timedelta(days=i)
        day_str = current_day.isoformat()
        day_data = stats_map.get(day_str, {"total": 0, "completed": 0})

        total = day_data["total"]
        completed = day_data["completed"]

        weekly_breakdown.append({
            "date": day_str,
            "day": current_day.strftime("%a"),  # "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"
            "total_tasks": total,
            "completed_tasks": completed,
            "pending_tasks": total - completed
        })

    return {
        "weekly_breakdown": weekly_breakdown
    }


# 4. Monthly Breakdown Route (Current Month: 4 Weeks)
@router.get("/monthly")
def get_monthly_analytics(
    current_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    today = current_date or datetime.now(timezone.utc).date()
    
    # Start and end of the current month
    start_of_month = date(today.year, today.month, 1)
    _, last_day = calendar.monthrange(today.year, today.month)
    end_of_month = date(today.year, today.month, last_day)

    task_target_date = func.coalesce(
        func.date(Task.due_time),
        cast(Task.created_at, Date)
    ).label("scheduled_date")

    # Fetch all tasks scheduled anywhere in the current month
    tasks = (
        db.query(
            task_target_date,
            Task.is_completed
        )
        .filter(
            Task.user_id == current_user.id,
            task_target_date >= start_of_month,
            task_target_date <= end_of_month
        )
        .all()
    )

    # Initialize 4 weeks buckets
    weeks_data = [
        {
            "week": f"Week {i + 1}",
            "total_tasks": 0,
            "completed_tasks": 0,
            "pending_tasks": 0
        }
        for i in range(4)
    ]

    # Bucket each task into Week 1 (days 1-7), Week 2 (8-14), Week 3 (15-21), Week 4 (22+)
    for task in tasks:
        task_d = task.scheduled_date
        if isinstance(task_d, str):
            task_d = date.fromisoformat(task_d)

        day_of_month = task_d.day
        week_index = min((day_of_month - 1) // 7, 3)

        weeks_data[week_index]["total_tasks"] += 1
        if task.is_completed:
            weeks_data[week_index]["completed_tasks"] += 1

    for w in weeks_data:
        w["pending_tasks"] = w["total_tasks"] - w["completed_tasks"]

    return {
        "monthly_breakdown": weeks_data
    }
