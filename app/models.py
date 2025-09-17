from sqlmodel import SQLModel, Field, Relationship, JSON, Column
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from enum import Enum
from decimal import Decimal


# Enums for better type safety
class UserRole(str, Enum):
    EMPLOYEE = "employee"
    MANAGER = "manager"
    HR = "hr"


class AttendanceStatus(str, Enum):
    PRESENT = "present"
    ABSENT = "absent"
    LATE = "late"
    EARLY_LEAVE = "early_leave"


class AttendanceActionType(str, Enum):
    CHECK_IN = "check_in"
    CHECK_OUT = "check_out"


# Persistent models (stored in database)
class User(SQLModel, table=True):
    __tablename__ = "users"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    employee_id: str = Field(unique=True, max_length=20)  # Company employee ID
    email: str = Field(unique=True, max_length=255, regex=r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
    password_hash: str = Field(max_length=255)
    first_name: str = Field(max_length=100)
    last_name: str = Field(max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)
    role: UserRole = Field(default=UserRole.EMPLOYEE)
    department: Optional[str] = Field(default=None, max_length=100)
    position: Optional[str] = Field(default=None, max_length=100)
    hire_date: Optional[date] = Field(default=None)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default=None)

    # Relationships
    face_data: List["FaceData"] = Relationship(back_populates="user")
    attendance_records: List["AttendanceRecord"] = Relationship(back_populates="user")
    created_reports: List["AttendanceReport"] = Relationship(back_populates="created_by_user")


class FaceData(SQLModel, table=True):
    __tablename__ = "face_data"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id")
    face_encoding: str = Field()  # Serialized face encoding data
    image_path: Optional[str] = Field(default=None, max_length=255)  # Path to original image
    is_primary: bool = Field(default=False)  # Primary face for recognition
    confidence_score: Optional[Decimal] = Field(default=None, decimal_places=4, max_digits=6)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    user: User = Relationship(back_populates="face_data")


class AttendanceRecord(SQLModel, table=True):
    __tablename__ = "attendance_records"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id")
    attendance_date: date = Field()
    check_in_time: Optional[datetime] = Field(default=None)
    check_out_time: Optional[datetime] = Field(default=None)
    status: AttendanceStatus = Field(default=AttendanceStatus.ABSENT)

    # Geolocation data
    check_in_location: Optional[Dict[str, Any]] = Field(
        default=None, sa_column=Column(JSON)
    )  # {"lat": float, "lng": float, "address": str}
    check_out_location: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))

    # Face recognition confidence scores
    check_in_confidence: Optional[Decimal] = Field(default=None, decimal_places=4, max_digits=6)
    check_out_confidence: Optional[Decimal] = Field(default=None, decimal_places=4, max_digits=6)

    # Work duration in minutes
    work_duration_minutes: Optional[int] = Field(default=None)

    # Optional notes
    notes: Optional[str] = Field(default=None, max_length=500)

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default=None)

    # Relationships
    user: User = Relationship(back_populates="attendance_records")


class AttendanceLog(SQLModel, table=True):
    __tablename__ = "attendance_logs"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id")
    action: AttendanceActionType = Field()
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    # Geolocation data
    location: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))

    # Face recognition data
    face_confidence: Optional[Decimal] = Field(default=None, decimal_places=4, max_digits=6)
    face_image_path: Optional[str] = Field(default=None, max_length=255)

    # Device/browser info
    user_agent: Optional[str] = Field(default=None, max_length=500)
    ip_address: Optional[str] = Field(default=None, max_length=45)

    # Success/failure status
    success: bool = Field(default=True)
    failure_reason: Optional[str] = Field(default=None, max_length=255)


class AttendanceReport(SQLModel, table=True):
    __tablename__ = "attendance_reports"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(max_length=200)
    report_type: str = Field(max_length=50)  # "weekly", "monthly", "custom"
    start_date: date = Field()
    end_date: date = Field()

    # Report configuration
    included_departments: Optional[List[str]] = Field(default=None, sa_column=Column(JSON))
    included_users: Optional[List[int]] = Field(default=None, sa_column=Column(JSON))

    # Report data (cached for performance)
    report_data: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))

    # Metadata
    created_by: int = Field(foreign_key="users.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    file_path: Optional[str] = Field(default=None, max_length=255)  # Path to generated report file

    # Relationships
    created_by_user: User = Relationship(back_populates="created_reports")


class CompanySettings(SQLModel, table=True):
    __tablename__ = "company_settings"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    company_name: str = Field(default="CV Hafas", max_length=200)

    # Work schedule settings
    work_start_time: str = Field(default="08:00", max_length=5)  # HH:MM format
    work_end_time: str = Field(default="17:00", max_length=5)
    break_duration_minutes: int = Field(default=60)
    late_threshold_minutes: int = Field(default=15)
    early_leave_threshold_minutes: int = Field(default=30)

    # Location settings for geofencing
    office_location: Dict[str, Any] = Field(
        default={}, sa_column=Column(JSON)
    )  # {"lat": float, "lng": float, "radius": float}

    # Face recognition settings
    face_recognition_threshold: Decimal = Field(default=Decimal("0.6"), decimal_places=4, max_digits=6)
    require_geolocation: bool = Field(default=True)

    # Notification settings
    notification_settings: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))

    updated_at: datetime = Field(default_factory=datetime.utcnow)


# Non-persistent schemas (for validation, forms, API requests/responses)
class UserCreate(SQLModel, table=False):
    employee_id: str = Field(max_length=20)
    email: str = Field(max_length=255)
    password: str = Field(min_length=8, max_length=100)
    first_name: str = Field(max_length=100)
    last_name: str = Field(max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)
    role: UserRole = Field(default=UserRole.EMPLOYEE)
    department: Optional[str] = Field(default=None, max_length=100)
    position: Optional[str] = Field(default=None, max_length=100)
    hire_date: Optional[date] = Field(default=None)


class UserUpdate(SQLModel, table=False):
    email: Optional[str] = Field(default=None, max_length=255)
    first_name: Optional[str] = Field(default=None, max_length=100)
    last_name: Optional[str] = Field(default=None, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)
    department: Optional[str] = Field(default=None, max_length=100)
    position: Optional[str] = Field(default=None, max_length=100)
    hire_date: Optional[date] = Field(default=None)
    is_active: Optional[bool] = Field(default=None)


class UserResponse(SQLModel, table=False):
    id: int
    employee_id: str
    email: str
    first_name: str
    last_name: str
    phone: Optional[str]
    role: UserRole
    department: Optional[str]
    position: Optional[str]
    hire_date: Optional[date]
    is_active: bool
    created_at: str  # ISO format


class FaceDataCreate(SQLModel, table=False):
    face_encoding: str
    image_path: Optional[str] = Field(default=None)
    is_primary: bool = Field(default=False)
    confidence_score: Optional[Decimal] = Field(default=None)


class AttendanceActionRequest(SQLModel, table=False):
    action: AttendanceActionType
    location: Optional[Dict[str, Any]] = Field(default=None)
    face_encoding: Optional[str] = Field(default=None)
    face_image_path: Optional[str] = Field(default=None)


class AttendanceRecordCreate(SQLModel, table=False):
    user_id: int
    attendance_date: date
    check_in_time: Optional[datetime] = Field(default=None)
    check_out_time: Optional[datetime] = Field(default=None)
    check_in_location: Optional[Dict[str, Any]] = Field(default=None)
    check_out_location: Optional[Dict[str, Any]] = Field(default=None)
    notes: Optional[str] = Field(default=None, max_length=500)


class AttendanceRecordResponse(SQLModel, table=False):
    id: int
    user_id: int
    attendance_date: str  # ISO format
    check_in_time: Optional[str]  # ISO format
    check_out_time: Optional[str]  # ISO format
    status: AttendanceStatus
    work_duration_minutes: Optional[int]
    notes: Optional[str]


class AttendanceSummary(SQLModel, table=False):
    user_id: int
    period_start: str  # ISO format
    period_end: str  # ISO format
    total_days: int
    present_days: int
    absent_days: int
    late_days: int
    early_leave_days: int
    total_work_hours: Decimal
    average_check_in_time: Optional[str]  # Time format
    average_check_out_time: Optional[str]  # Time format


class ReportRequest(SQLModel, table=False):
    title: str = Field(max_length=200)
    report_type: str = Field(max_length=50)
    start_date: date
    end_date: date
    included_departments: Optional[List[str]] = Field(default=None)
    included_users: Optional[List[int]] = Field(default=None)


class DashboardData(SQLModel, table=False):
    total_employees: int
    present_today: int
    absent_today: int
    late_today: int
    recent_check_ins: List[Dict[str, Any]]
    attendance_trend: Dict[str, Any]  # Chart data
    department_summary: List[Dict[str, Any]]
