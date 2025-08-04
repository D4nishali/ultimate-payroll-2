# Fixed routers/admin.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from models.user import User, RoleEnum
from models.payroll import Payroll
from models.loan import Loan
from models.leave import Leave
from schemas.user import UserCreate, UserOut
from utils.auth import get_current_user, hash_password, require_admin
from services.payroll import calculate_payroll
from database import get_db
import csv
from fastapi.responses import StreamingResponse
from io import StringIO

router = APIRouter(prefix="/admin", tags=["Admin"])

@router.post("/add-user", response_model=UserOut)
def create_user(user: UserCreate, db: Session = Depends(get_db), current_admin: User = Depends(require_admin)):
    # Check if username already exists
    if db.query(User).filter(User.username == user.username).first():
        raise HTTPException(status_code=400, detail="Username already exists")
    
    # Check if employee_id already exists
    if db.query(User).filter(User.employee_id == user.employee_id).first():
        raise HTTPException(status_code=400, detail="Employee ID already exists")
    
    # Hash password and create user
    hashed_pw = hash_password(user.password)
    new_user = User(
        name=user.name,
        username=user.username,
        phone=user.phone,
        employee_id=user.employee_id,
        role=user.role,
        hashed_password=hashed_pw
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.delete("/delete-user/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db), current_admin: User = Depends(require_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Don't allow deleting the current admin
    if user.id == current_admin.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    
    db.delete(user)
    db.commit()
    return {"message": f"User {user.username} deleted successfully"}

@router.patch("/promote/{user_id}")
def promote_user(user_id: int, db: Session = Depends(get_db), current_admin: User = Depends(require_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user.role == RoleEnum.admin:
        raise HTTPException(status_code=400, detail="User is already an admin")
    
    user.role = RoleEnum.manager
    db.commit()
    db.refresh(user)
    return {"message": f"User {user.username} promoted to manager"}

@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), current_admin: User = Depends(require_admin)):
    users = db.query(User).all()
    return users

@router.post("/generate-payroll/{user_id}")
def generate_user_payroll(
    user_id: int, 
    month: str, 
    year: int, 
    db: Session = Depends(get_db), 
    current_admin: User = Depends(require_admin)
):
    employee = db.query(User).filter(User.id == user_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    # Check if payroll already exists for this month/year
    existing_payroll = db.query(Payroll).filter(
        Payroll.employee_id == user_id,
        Payroll.month == month,
        Payroll.year == year
    ).first()
    
    if existing_payroll:
        raise HTTPException(status_code=400, detail="Payroll already generated for this period")
    
    payroll = calculate_payroll(db, employee, month, year)
    return {
        "message": "Payroll generated successfully",
        "payroll": {
            "employee_name": employee.name,
            "month": payroll.month,
            "year": payroll.year,
            "net_salary": payroll.net_salary
        }
    }

@router.get("/payroll-report")
def payroll_report(month: str, year: int, db: Session = Depends(get_db), current_admin: User = Depends(require_admin)):
    payrolls = db.query(Payroll).filter(
        Payroll.month == month,
        Payroll.year == year
    ).all()
    
    report_data = []
    for payroll in payrolls:
        report_data.append({
            "employee_name": payroll.employee.name,
            "employee_id": payroll.employee.employee_id,
            "base_salary": payroll.base_salary,
            "days_present": payroll.days_present,
            "leaves_taken": payroll.leaves_taken,
            "loan_deduction": payroll.loan_deduction,
            "net_salary": payroll.net_salary
        })
    
    return {
        "month": month,
        "year": year,
        "total_employees": len(report_data),
        "total_payout": sum(p["net_salary"] for p in report_data),
        "payrolls": report_data
    }

@router.get("/payroll-export-csv")
def export_payroll_csv(month: str, year: int, db: Session = Depends(get_db), current_admin: User = Depends(require_admin)):
    payrolls = db.query(Payroll).filter(
        Payroll.month == month, 
        Payroll.year == year
    ).all()
    
    def generate():
        buffer = StringIO()
        writer = csv.writer(buffer)
        
        # Write header
        writer.writerow([
            "Employee Name", "Employee ID", "Month", "Year", 
            "Base Salary", "Days Present", "Leaves Taken", 
            "Loan Deduction", "Net Salary"
        ])
        
        # Write data
        for p in payrolls:
            writer.writerow([
                p.employee.name,
                p.employee.employee_id,
                p.month, 
                p.year,
                p.base_salary,
                p.days_present,
                p.leaves_taken,
                p.loan_deduction,
                p.net_salary
            ])
        
        buffer.seek(0)
        return buffer.read()

    return StreamingResponse(
        iter([generate()]), 
        media_type="text/csv", 
        headers={"Content-Disposition": f"attachment; filename=payroll_{month}_{year}.csv"}
    )

@router.get("/dashboard-summary")
def dashboard_summary(db: Session = Depends(get_db), current_admin: User = Depends(require_admin)):
    total_employees = db.query(User).filter(User.role == RoleEnum.employee).count()
    approved_loans = db.query(Loan).filter(Loan.status == "approved").count()
    approved_leaves = db.query(Leave).filter(Leave.status == "approved").count()
    
    # Calculate total payroll for current month
    from datetime import datetime
    current_month = datetime.now().strftime("%B")
    current_year = datetime.now().year
    
    monthly_payrolls = db.query(Payroll).filter(
        Payroll.month == current_month,
        Payroll.year == current_year
    ).all()
    
    total_payroll = sum(p.net_salary for p in monthly_payrolls)
    
    return {
        "total_employees": total_employees,
        "approved_loans": approved_loans,
        "approved_leaves": approved_leaves,
        "monthly_payroll": total_payroll,
        "pending_loans": db.query(Loan).filter(Loan.status == "pending").count(),
        "pending_leaves": db.query(Leave).filter(Leave.status == "pending").count()
    }