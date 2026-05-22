import uuid
import pytest
from datetime import datetime
from domain.models import Project, Task, Dependency
from domain.services import calculate_project_schedule

def test_basic_cpm_calculation():
    # 1. Подготовка данных (Arrange)
    project = Project(id=uuid.uuid4(), name="Test Project", start_date=datetime(2026, 5, 1, 9, 0))
    
    t1 = Task(id=uuid.uuid4(), name="Аналитика", duration_hours=16.0)
    t2 = Task(id=uuid.uuid4(), name="Разработка", duration_hours=24.0)
    t3 = Task(id=uuid.uuid4(), name="Тестирование", duration_hours=8.0)
    
    # t1 -> t2 -> t3
    dep1 = Dependency(id=uuid.uuid4(), predecessor_id=t1.id, follower_id=t2.id, type='FS')
    dep2 = Dependency(id=uuid.uuid4(), predecessor_id=t2.id, follower_id=t3.id, type='FS')
    
    project.tasks = [t1, t2, t3]
    project.dependencies = [dep1, dep2]

    # 2. Выполнение (Act)
    calculate_project_schedule(project)

    # 3. Проверка (Assert)
    # Проверяем, что ранний старт второй задачи позже окончания первой
    assert t2.early_start >= t1.early_finish
    
    # В линейном проекте все задачи должны быть критическими
    assert t1.is_critical is True
    assert t2.is_critical is True
    assert t3.is_critical is True
    
    # Проверяем расчет резервов
    assert t1.total_float == 0.0

def test_cycle_detection_raises_error():
    project = Project(id=uuid.uuid4(), name="Cycle Project")
    t1, t2 = Task(id=uuid.uuid4(), name="A", duration_hours=8), Task(id=uuid.uuid4(), name="B", duration_hours=8)
    
    # Создаем цикл: A -> B -> A
    d1 = Dependency(id=uuid.uuid4(), predecessor_id=t1.id, follower_id=t2.id)
    d2 = Dependency(id=uuid.uuid4(), predecessor_id=t2.id, follower_id=t1.id)
    
    project.tasks, project.dependencies = [t1, t2], [d1, d2]

    # Проверяем, что функция выбрасывает ValueError
    with pytest.raises(ValueError, match="Обнаружен цикл"):
        calculate_project_schedule(project)