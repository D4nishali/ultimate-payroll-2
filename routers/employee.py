# Fixed routers/employee.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from utils.auth import get_current_user
from models.leave import Leave
from models.loan import Loan
from models.attendance import Attendance
from models.user import User
from schemas.leave import LeaveCreate, LeaveOut
from schemas.loan import LoanCreate, LoanOut
from schemas.attendance import AttendanceCreate, AttendanceOut
from schemas.user import UserOut
from datetime import datetime, time
import datetime as dt

router = APIRouter(prefix="/employee", tags=["Employee"])

@router.get("/me", response_model=UserOut)
def get_profile(current_user: User = Depends(get_current_user)):
    """Get current user profile"""
    return current_user

@router.post("/apply-leave", response_model=LeaveOut)
def apply_leave(data: LeaveCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Apply for leave"""
    
    # Validate dates
    if data.start_date > data.end_date:
        raise HTTPException(status_code=400, detail="Start date cannot be after end date")
    
    if data.start_date < dt.date.today():
        raise HTTPException(status_code=400, detail="Cannot apply for leave in the past")
    
    # Check for overlapping leaves
    overlapping_leave = db.query(Leave).filter(
        Leave.employee_id == user.id,
        Leave.status.in_(["pending", "approved"]),
        Leave.start_date <= data.end_date,
        Leave.end_date >= data.start_date
    ).first()
    
    if overlapping_leave:
        raise HTTPException(status_code=400, detail="You already have a leave request for overlapping dates")
    
    # Create leave application
    leave = Leave(
        employee_id=user.id,
        start_date=data.start_date,
        end_date=data.end_date,
        reason=data.reason,
        status="pending"
    )
    
    db.add(leave)
    db.commit()
    db.refresh(leave)
    return leave

@router.post("/apply-loan", response_model=LoanOut)
def apply_loan(data: LoanCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Apply for loan"""
    
    # Validate loan amount
    if data.amount <= 0:
        raise HTTPException(status_code=400, detail="Loan amount must be positive")
    
    if data.amount > 500000:  # Max loan limit
        raise HTTPException(status_code=400, detail="Loan amount exceeds maximum limit of ₹5,00,000")
    
    # Check if user has pending loan applications
    pending_loan = db.query(Loan).filter(
        Loan.employee_id == user.id,
        Loan.status == "pending"
    ).first()
    
    if pending_loan:
        raise HTTPException(status_code=400, detail="You already have a pending loan application")
    
    # Create loan application
    loan = Loan(
        employee_id=user.id,
        loan_type=data.loan_type,
        amount=data.amount,
        term_months=data.term_months,
        status="pending"
    )
    
    db.add(loan)
    db.commit()
    db.refresh(loan)
    return loan

@router.post("/mark-attendance", response_model=AttendanceOut)
def mark_attendance(data: AttendanceCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Mark daily attendance"""
    
    today = dt.date.today()
    
    # Check if attendance already marked for today
    existing_attendance = db.query(Attendance).filter(
        Attendance.employee_id == user.id,
        Attendance.date == today
    ).first()
    
    if existing_attendance:
        raise HTTPException(status_code=400, detail="Attendance already marked for today")
    
    # Validate time (should be within working hours)
    current_time = datetime.now().time()
    work_start = time(6, 0)  # 6:00 AM
    work_end = time(23, 59)   # 11:59 PM
    
    if not (work_start <= data.time_in <= work_end):
        raise HTTPException(status_code=400, detail="Attendance can only be marked between 6:00 AM and 11:59 PM")
    
    # Create attendance record
    attendance = Attendance(
        employee_id=user.id,
        date=today,
        time_in=data.time_in
    )
    
    db.add(attendance)
    db.commit()
    db.refresh(attendance)
    return attendance

@router.get("/my-leaves")
def get_my_leaves(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Get current user's leave history"""
    leaves = db.query(Leave).filter(Leave.employee_id == user.id).order_by(Leave.start_date.desc()).all()
    return leaves

@router.get("/my-loans")
def get_my_loans(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Get current user's loan history"""
    loans = db.query(Loan).filter(Loan.employee_id == user.id).order_by(Loan.id.desc()).all()
    return loans

@router.get("/my-attendance")
def get_my_attendance(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Get current user's attendance history"""
    attendances = db.query(Attendance).filter(
        Attendance.employee_id == user.id
    ).order_by(Attendance.date.desc()).limit(30).all()  # Last 30 days
    return attendances