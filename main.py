import uuid
from infrastructure.db.database import SessionLocal
from infrastructure.db.models import Project as OrmProject, Task as OrmTask, Dependency as OrmDependency
from infrastructure.db.repositories import SqlAlchemyProjectRepository
from application.services import ProjectSchedulingService

if __name__ == "__main__":
    # --- Шаг 1: Наполнение тестовой БД через ORM-инфраструктуру ---
    with SessionLocal() as init_session:
        print("--- Создание инфраструктурного состояния проекта ---")
        project_id = uuid.uuid4()
        custom_settings = {
            "workDays": [1, 2, 3, 4, 5],
            "workingHours": {"start": 9, "end": 18}
        }
        
        db_project = OrmProject(id=project_id, name="Тестовый DDD проект", settings=custom_settings)
        init_session.add(db_project)
        
        t1_id, t2_id, t3_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
        t1 = OrmTask(id=t1_id, project_id=project_id, name="Задача 1", duration_hours=16.0)
        t2 = OrmTask(id=t2_id, project_id=project_id, name="Задача 2", duration_hours=8.0)
        t3 = OrmTask(id=t3_id, project_id=project_id, name="Задача 3", duration_hours=9.0)
        init_session.add_all([t1, t2, t3])
        
        dep1 = OrmDependency(project_id=project_id, predecessor_id=t1_id, follower_id=t2_id, type='FF', lag_hours=0)
        dep2 = OrmDependency(project_id=project_id, predecessor_id=t2_id, follower_id=t3_id, type='FF', lag_hours=0)
        init_session.add_all([dep1, dep2])
        
        init_session.commit()
        print(f"Проект успешно инициализирован в базе. ID: {project_id}\n")

    # --- Шаг 2: Выполнение чистого DDD Use Case ---
    with SessionLocal() as session:
        print("--- Оркестрация через Прикладной Сервис ---")
        repository = SqlAlchemyProjectRepository(session)
        scheduling_service = ProjectSchedulingService(repository, session)
        
        success, message = scheduling_service.calculate_and_save_schedule(project_id)
        print(f"Результат выполнения сценария: {success} | Сообщение: {message}\n")

    # --- Шаг 3: Чтение через Доменный Агрегат для проверки ---
    with SessionLocal() as read_session:
        print("--- Контрольный вывод агрегированных данных ---")
        repository = SqlAlchemyProjectRepository(read_session)
        project_domain = repository.get_by_id(project_id)
        
        print(f"Проект: {project_domain.name}")
        print("=" * 70)
        for task in project_domain.tasks:
            print(f"Задача: '{task.name}'")
            print(f"  Ранний Старт: {task.early_start} | Ранний Финиш: {task.early_finish}")
            print(f"  Резерв времени: {task.total_float} ч. | Критическая: {task.is_critical}")
            print("-" * 70)