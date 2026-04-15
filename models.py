import uuid
from datetime import datetime
from typing import Optional, List

from sqlalchemy import ForeignKey, DateTime, Numeric, String, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func

class Base(DeclarativeBase):
    pass

class Project(Base):
    __tablename__ = 'projects'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String, nullable=False)
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    settings: Mapped[Optional[dict]] = mapped_column(JSONB, default=lambda: {"workDays": [1, 2, 3, 4, 5], "workingHours": {"end": "18:00", "start": "09:00"}})

    # Связи
    tasks: Mapped[List["Task"]] = relationship("Task", back_populates="project", cascade="all, delete-orphan")
    dependencies: Mapped[List["Dependency"]] = relationship("Dependency", back_populates="project", cascade="all, delete-orphan")
    calendar_exceptions: Mapped[List["CalendarException"]] = relationship("CalendarException", back_populates="project", cascade="all, delete-orphan")


class Task(Base):
    __tablename__ = 'tasks'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey('projects.id', ondelete='CASCADE'))
    parent_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey('tasks.id', ondelete='CASCADE'))
    name: Mapped[str] = mapped_column(String, nullable=False)
    duration_hours: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), default=60)
    
    early_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    early_finish: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    late_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    late_finish: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    
    total_float: Mapped[Optional[int]] = mapped_column(Integer, default=0)
    is_critical: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)
    sort_order: Mapped[Optional[int]] = mapped_column(Integer, server_default=func.nextval('tasks_sort_order_seq'))

    # ИСПРАВЛЕННЫЕ СВЯЗИ:
    project: Mapped["Project"] = relationship("Project", back_populates="tasks")
    
    # Иерархия (родитель-ребенок)
    parent: Mapped[Optional["Task"]] = relationship("Task", remote_side=[id], back_populates="subtasks")
    subtasks: Mapped[List["Task"]] = relationship("Task", back_populates="parent", cascade="all, delete-orphan")


class Dependency(Base):
    __tablename__ = 'dependencies'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey('projects.id', ondelete='CASCADE'))
    predecessor_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey('tasks.id', ondelete='CASCADE'))
    follower_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey('tasks.id', ondelete='CASCADE'))
    type: Mapped[str] = mapped_column(String, default='FS')
    lag_hours: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), default=0)

    # Связи
    project: Mapped["Project"] = relationship("Project", back_populates="dependencies")
    predecessor: Mapped["Task"] = relationship("Task", foreign_keys=[predecessor_id])
    follower: Mapped["Task"] = relationship("Task", foreign_keys=[follower_id])


class CalendarException(Base):
    __tablename__ = 'calendar_exceptions'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey('projects.id', ondelete='CASCADE'))
    exception_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)  # В БД DATE, но SQLAlchemy может работать через DateTime или Date
    is_working: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)

    # Связи
    project: Mapped["Project"] = relationship("Project", back_populates="calendar_exceptions")