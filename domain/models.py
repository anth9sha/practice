import uuid
from datetime import datetime, date
from typing import List, Optional, Dict, Any

class CalendarException:
    """Сущность исключения из календаря (праздник или перенесенный рабочий день)."""
    def __init__(
        self, 
        id: uuid.UUID, 
        exception_date: date, 
        is_working: bool = False
    ):
        self.id = id
        self.exception_date = exception_date
        self.is_working = is_working


class Dependency:
    """Сущность связи между задачами (зависимость в сетевом графике)."""
    def __init__(
        self, 
        id: uuid.UUID, 
        predecessor_id: uuid.UUID, 
        follower_id: uuid.UUID, 
        type: str = 'FS', 
        lag_hours: float = 0.0
    ):
        self.id = id
        self.predecessor_id = predecessor_id
        self.follower_id = follower_id
        self.type = type
        self.lag_hours = lag_hours


class Task:
    """Сущность задачи, содержащая как исходные данные, так и расчетные параметры CPM."""
    def __init__(
        self, 
        id: uuid.UUID, 
        name: str, 
        duration_hours: float,
        parent_id: Optional[uuid.UUID] = None,
        early_start: Optional[datetime] = None,
        early_finish: Optional[datetime] = None,
        late_start: Optional[datetime] = None,
        late_finish: Optional[datetime] = None,
        total_float: float = 0.0,
        is_critical: bool = False,
        color: str = '#1976d2'
    ):
        self.id = id
        self.name = name
        self.duration_hours = duration_hours
        self.parent_id = parent_id
        
        # Расчетные параметры метода критического пути (CPM)
        self.early_start = early_start
        self.early_finish = early_finish
        self.late_start = late_start
        self.late_finish = late_finish
        self.total_float = total_float
        self.is_critical = is_critical
        self.color = color


class Project:
    """Корень Агрегата (Aggregate Root). 
    Управляет жизненным циклом проекта и его внутренними элементами.
    """
    def __init__(
        self, 
        id: uuid.UUID, 
        name: str, 
        start_date: Optional[datetime] = None,
        settings: Optional[Dict[str, Any]] = None,
        tasks: Optional[List[Task]] = None,
        dependencies: Optional[List[Dependency]] = None,
        calendar_exceptions: Optional[List[CalendarException]] = None
    ):
        self.id = id
        self.name = name
        self.start_date = start_date or datetime.now()
        
        # Дефолтные настройки календаря
        self.settings = settings or {
            "workDays": [1, 2, 3, 4, 5], 
            "workingHours": {"start": "09:00", "end": "18:00"}
        }
        
        self.tasks = tasks or []
        self.dependencies = dependencies or []
        self.calendar_exceptions = calendar_exceptions or []

    def get_holidays_set(self) -> set[date]:
        """Удобный доменный метод для получения множества нерабочих дней."""
        holidays = set()
        for ex in self.calendar_exceptions:
            if not ex.is_working:
                # Безопасно приводим к типу date для корректного сравнения внутри алгоритмов
                if isinstance(ex.exception_date, datetime):
                    holidays.add(ex.exception_date.date())
                else:
                    holidays.add(ex.exception_date)
        return holidays