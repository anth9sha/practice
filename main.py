import uuid
from datetime import datetime
from database import SessionLocal
from db_funcs import ProjectRepository
from models import Dependency as OrmDependency
import planning_engine


def calculate_project_schedule_service(project_id, db_session):
    try:
        # В planning_engine.py должна быть эта функция, вызывающая шаги 1, 2, 3
        planning_engine.plan_project_schedule(project_id, db_session)
        return True, "Расчет выполнен успешно"
    except Exception as e:
        db_session.rollback()
        return False, str(e)


if __name__ == "__main__":
    with SessionLocal() as db:
        repo = ProjectRepository(db)

        try:
            # 1. Создаем проект с настройками (явно задаем числа, чтобы не было ошибок)
            print("--- Создание данных ---")
            custom_settings = {
                "workDays": [1, 2, 3, 4, 5],
                "workingHours": {"start": 9, "end": 18}
            }
            new_project = repo.create_project(name="Веб-сервис Ганта", settings=custom_settings)

            # 2. Создаем задачи
            t1 = repo.create_task(new_project.id, "Аналитика", 16.0)
            t2 = repo.create_task(new_project.id, "Разработка", 8.0)
            t3 = repo.create_task(new_project.id, "Тестирование", 9.0)

            # 3. Создаем связь (Finish-to-Start)
            dep = OrmDependency(
                project_id=new_project.id,
                predecessor_id=t1.id,
                follower_id=t2.id,
                type='FF',
                lag_hours=0
            )
            dep = OrmDependency(
                project_id=new_project.id,
                predecessor_id=t2.id,
                follower_id=t3.id,
                type='FS',
                lag_hours=0
            )
            db.add(dep)
            db.commit()  # Фиксируем структуру перед расчетом

            print(f"Проект создан: {new_project.id}")

            # 4. Запуск расчета
            print("\n--- Запуск планировщика ---")
            success, message = calculate_project_schedule_service(new_project.id, db)

            if success:
                print(f"Результат: {message}")
                # Перезагружаем задачи для проверки
                tasks = repo.get_tasks_by_project(new_project.id)
                for t in tasks:
                    print(f"Задача: {t.name}")
                    print(f"  Старт: {t.early_start} | Финиш: {t.early_finish}")
                    print(f"  Критическая: {t.is_critical} | Резерв: {t.total_float}")
            else:
                print(f"Ошибка: {message}")

        except Exception as e:
            db.rollback()
            print(f"Критический сбой: {e}")