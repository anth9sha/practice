import uuid
from infrastructure.db.database import SessionLocal
from infrastructure.db.models import Project as OrmProject, Task as OrmTask, Dependency as OrmDependency
from infrastructure.db.repositories import SqlAlchemyProjectRepository
from application.services import ProjectSchedulingService

if __name__ == "__main__":
    # --- ЭТАП 1: Подготовка тестовой БД ---
    # Имитируем ситуацию, когда данные уже сохранены пользователем в базу
    with SessionLocal() as init_session:
        print("--- [Инфраструктура] Создание тестовых данных в БД ---")
        
        project_id = uuid.uuid4()
        custom_settings = {
            "workDays": [1, 2, 3, 4, 5],
            "workingHours": {"start": "09:00", "end": "18:00"}
        }
        
        db_project = OrmProject(id=project_id, name="DDD Рефакторинг Гаранта", settings=custom_settings)
        init_session.add(db_project)
        
        # Создаем задачи (анемичные ORM-строки)
        t1_id, t2_id, t3_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
        t1 = OrmTask(id=t1_id, project_id=project_id, name="Проектирование API", duration_hours=16.0)
        t2 = OrmTask(id=t2_id, project_id=project_id, name="Разработка Ядра", duration_hours=8.0)
        t3 = OrmTask(id=t3_id, project_id=project_id, name="Интеграционное тестирование", duration_hours=9.0)
        init_session.add_all([t1, t2, t3])
        
        # Создаем связи (Finish-to-Finish, как в исходном коде)
        dep1 = OrmDependency(project_id=project_id, predecessor_id=t1_id, follower_id=t2_id, type='FF', lag_hours=0)
        dep2 = OrmDependency(project_id=project_id, predecessor_id=t2_id, follower_id=t3_id, type='FF', lag_hours=0)
        init_session.add_all([dep1, dep2])
        
        init_session.commit()
        print(f"Тестовый проект сохранен с ID: {project_id}\n")


    # --- ЭТАП 2: Выполнение бизнес-сценария (DDD) ---
    # Открываем новую «чистую» сессию запроса
    with SessionLocal() as session:
        print("--- [Приложение] Сборка слоев и запуск планировщика ---")
        
        # Инверсия зависимостей в действии: собираем пирог снизу вверх
        repository = SqlAlchemyProjectRepository(session)
        scheduling_service = ProjectSchedulingService(repository, session)
        
        # Запускаем Use Case
        success, message = scheduling_service.calculate_and_save_schedule(project_id)
        print(f"Статус выполнения: {success} | Сообщение: {message}\n")


    # --- ЭТАП 3: Контрольная проверка результатов ---
    with SessionLocal() as read_session:
        print("--- [Презентация] Чтение результатов через Доменный Агрегат ---")
        
        # Загружаем данные. Репозиторий автоматически прогонит ORM через мапперы
        repository = SqlAlchemyProjectRepository(read_session)
        project_domain = repository.get_by_id(project_id)
        
        print(f"Проект: {project_domain.name}")
        print("=" * 60)
        for task in project_domain.tasks:
            print(f"Задача: '{task.name}'")
            print(f"  Ранний Старт: {task.early_start} | Ранний Финиш: {task.early_finish}")
            print(f"  Поздний Старт: {task.late_start} | Поздний Финиш: {task.late_finish}")
            print(f"  Резерв времени: {task.total_float} ч. | Критическая: {task.is_critical}")
            print("-" * 60)