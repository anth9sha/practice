import uuid
import random
from infrastructure.db.database import SessionLocal
from infrastructure.db.models import Project as OrmProject, Task as OrmTask, Dependency as OrmDependency

def seed_database(num_tasks=30):
    """
    Создает проект, задачи и зависимости напрямую через SQLAlchemy ORM.
    """
    db = SessionLocal()
    try:
        print(f"--- Начало генерации проекта на {num_tasks} задач ---")
        
        # 1. Создаем проект
        project_id = uuid.uuid4()
        orm_project = OrmProject(
            id=project_id, 
            name=f"Тестовый проект ({num_tasks} задач)"
        )
        db.add(orm_project)
        
        # 2. Создаем задачи
        tasks = []
        for i in range(num_tasks):
            t = OrmTask(
                id=uuid.uuid4(), 
                project_id=project_id, 
                name=f"Task {i}",
                duration_hours=random.randint(4, 40)
            )
            tasks.append(t)
            orm_project.tasks.append(t)
        
        # 3. Создаем зависимости напрямую (без копирования из домена)
        # Каждая задача зависит от 1-3 предыдущих
        dependencies_count = 0
        for i in range(1, num_tasks):
            num_deps = random.randint(1, min(3, i))
            predecessors = random.sample(tasks[:i], num_deps)
            
            for pred in predecessors:
                dep = OrmDependency(
                    id=uuid.uuid4(),
                    project_id=project_id,
                    predecessor_id=pred.id,
                    follower_id=tasks[i].id,
                    type='FS',
                    lag_hours=0
                )
                orm_project.dependencies.append(dep)
                dependencies_count += 1
        
        # Фиксация изменений в БД
        db.commit()
        print(f"✅ УСПЕХ! Проект сохранен.")
        print(f"Задач: {len(tasks)}, Зависимостей: {dependencies_count}")
        
    except Exception as e:
        db.rollback()
        print(f"❌ Ошибка при сохранении в БД: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    # Вы можете менять количество задач здесь
    seed_database(num_tasks=10)