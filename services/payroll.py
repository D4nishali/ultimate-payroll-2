# Fixed services/payroll.py
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from models.user import User
from models.payroll import Payroll
from models.attendance import Attendance
from models.leave import Leave
from models.loan import Loan
from calendar import monthrange

def calculate_payroll(db: Session, employee: User, month: str, year: int):
    """Calculate payroll for an employee for a specific month/year"""
    
    # Base salary (you can make this configurable per employee later)
    base_salary = 50000  # Base monthly salary
    
    # Get number of working days in the month (excluding weekends)
    days_in_month = monthrange(year, get_month_number(month))[1]
    working_days = calculate_working_days(year, get_month_number(month))
    
    # Get attendance count for the month
    attendance_count = get_attendance_count(db, employee.id, month, year)
    
    # Get approved leaves for the month
    approved_leaves = get_approved_leaves(db, employee.id, month, year)
    
    # Get monthly loan deduction
    loan_deduction = get_monthly_loan_deduction(db, employee.id)
    
    # Calculate actual working days (attendance + approved leaves)
    effective_working_days = min(attendance_count + approved_leaves, working_days)
    
    # Calculate salary based on attendance
    # Salary = (base_salary * effective_working_days) / total_working_days - loan_deduction
    attendance_salary = (base_salary * effective_working_days) / working_days
    net_salary = max(0, attendance_salary - loan_deduction)  # Ensure non-negative
    
    # Create payroll record
    payroll = Payroll(
        employee_id=employee.id,
        month=month,
        year=year,
        base_salary=base_salary,
        days_present=attendance_count,
        leaves_taken=approved_leaves,
        loan_deduction=loan_deduction,
        net_salary=round(net_salary, 2)
    )
    
    db.add(payroll)
    db.commit()
    db.refresh(payroll)
    
    return payroll

def get_approved_leaves(db: Session, employee_id: int, month: str, year: int) -> int:
    """Get count of approved leaves for an employee in a specific month/year"""
    month_num = get_month_number(month)
    
    leaves = db.query(Leave).filter(
        Leave.employee_id == employee_id,
        Leave.status == "approved"
    ).all()
    
    leave_days = 0
    for leave in leaves:
        # Check if leave overlaps with the target month
        if (leave.start_date.year == year and leave.start_date.month == month_num) or \
           (leave.end_date.year == year and leave.end_date.month == month_num):
            
            # Calculate days in the target month
            month_start = datetime(year, month_num, 1).date()
            month_end = datetime(year, month_num, monthrange(year, month_num)[1]).date()
            
            overlap_start = max(leave.start_date, month_start)
            overlap_end = min(leave.end_date, month_end)
            
            if overlap_start <= overlap_end:
                leave_days += (overlap_end - overlap_start).days + 1
    
    return leave_days

def get_attendance_count(db: Session, employee_id: int, month: str, year: int) -> int:
    """Get attendance count for an employee in a specific month/year"""
    month_num = get_month_number(month)
    
    # Get attendance records for the month
    attendances = db.query(Attendance).filter(
        Attendance.employee_id == employee_id,
        Attendance.date >= datetime(year, month_num, 1).date(),
        Attendance.date <= datetime(year, month_num, monthrange(year, month_num)[1]).date()
    ).count()
    
    return attendances

def get_monthly_loan_deduction(db: Session, employee_id: int) -> float:
    """Calculate monthly loan deduction for an employee"""
    approved_loans = db.query(Loan).filter(
        Loan.employee_id == employee_id,
        Loan.status == "approved"
    ).all()
    
    total_deduction = 0
    for loan in approved_loans:
        # Calculate monthly installment
        monthly_installment = loan.amount / loan.term_months
        total_deduction += monthly_installment
    
    return round(total_deduction, 2)

def get_month_number(month_name: str) -> int:
    """Convert month name to number"""
    months = {
        'January': 1, 'February': 2, 'March': 3, 'April': 4,
        'May': 5, 'June': 6, 'July': 7, 'August': 8,
        'September': 9, 'October': 10, 'November': 11, 'December': 12
    }
    return months.get(month_name, 1)

def calculate_working_days(year: int, month: int) -> int:
    """Calculate working days in a month (excluding weekends)"""
    import calendar
    
    days_in_month = monthrange(year, month)[1]
    working_days = 0
    
    for day in range(1, days_in_month + 1):
        weekday = datetime(year, month, day).weekday()
        if weekday < 5:  # Monday = 0, Friday = 4
            working_days += 1
    
    return working_days