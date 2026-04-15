import uuid
from datetime import datetime, timedelta

# Подключаем наши модулы
from database import SessionLocal, engine
from models import Base, Project as OrmProject
from db_funcs import ProjectRepository

class Task:
    def __init__(self, id, duration):
        self.id = id
        self.duration = duration
        self.es = 0; self.ef = 0; self.ls = 0; self.lf = 0
        self.float = 0; self.is_critical = False

class Dependency:
    def __init__(self, pred_id, foll_id, type='FS', lag=0):
        self.predecessor_id = pred_id
        self.follower_id = foll_id
        self.type = type
        self.lag = lag

def get_task_by_id(tasks, task_id):
    return next((t for t in tasks if t.id == task_id), None)

def calculate_cpm_full(tasks, dependencies):
    for task in tasks:
        incoming = [d for d in dependencies if d.follower_id == task.id]
        
        if not incoming:
            task.es = 0
        else:
            options = []
            for d in incoming:
                pred = get_task_by_id(tasks, d.predecessor_id)
                
                if d.type == 'FS':  
                    options.append(pred.ef + d.lag)
                elif d.type == 'SS': 
                    options.append(pred.es + d.lag)
                elif d.type == 'FF': 
                    options.append(pred.ef + d.lag - task.duration)
                elif d.type == 'SF':
                    options.append(pred.es + d.lag - task.duration)
            
            task.es = max(options) if options else 0
        
        task.ef = task.es + task.duration

    project_finish = max((t.ef for t in tasks), default=0)

    for task in reversed(tasks):
        outgoing = [d for d in dependencies if d.predecessor_id == task.id]
        
        if not outgoing:
            task.lf = project_finish
        else:
            options = []
            for d in outgoing:
                foll = get_task_by_id(tasks, d.follower_id)
                
                if d.type == 'FS':
                    options.append(foll.ls - d.lag)
                elif d.type == 'SS':
                    options.append(foll.ls - d.lag + task.duration)
                elif d.type == 'FF':
                    options.append(foll.lf - d.lag)
                elif d.type == 'SF':
                    options.append(foll.lf - d.lag + task.duration)
            
            task.lf = min(options) if options else 0
            
        task.ls = task.lf - task.duration
        task.float = task.lf - task.ef # Или task.ls - task.es
        task.is_critical = (task.float <= 0.001) # Используем малый порог для дробных чисел

    return tasks

def find_cycle(tasks, dependencies):
    adj = {t.id: [] for t in tasks}
    for d in dependencies:
        if d.predecessor_id in adj:
            adj[d.predecessor_id].append(d.follower_id)

    visited = set()  
    rec_stack = set() 

    def has_cycle(v):
        visited.add(v)
        rec_stack.add(v)

        for neighbor in adj.get(v, []):
            if neighbor not in visited:
                if has_cycle(neighbor):
                    return True
            elif neighbor in rec_stack:
                return True

        rec_stack.remove(v)
        return False

    for task in tasks:
        if task.id not in visited:
            if has_cycle(task.id):
                return True 

    return False

def plan_project_schedule(project_id: uuid.UUID, db_session):
    repo = ProjectRepository(db_session)
    
    # 1. Берем проект и его задачи
    db_project = repo.get_project_with_tasks(project_id)
    db_tasks = repo.get_tasks_by_project(project_id)
    db_deps = repo.get_dependencies_by_project(project_id)

    # Дата старта проекта (если нет в базе, берем текущее время)
    proj_start = db_project.start_date or datetime.now()

    # 2. Превращаем в доменные модели для алгоритма
    domain_tasks = [Task(id=str(t.id), duration=float(t.duration_hours)) for t in db_tasks]
    domain_deps = [
        Dependency(
            pred_id=str(d.predecessor_id), 
            foll_id=str(d.follower_id), 
            type=d.type, 
            lag=float(d.lag_hours)
        ) for d in db_deps
    ]
    if find_cycle(domain_tasks, domain_deps):
        raise ValueError("Ошибка: Обнаружен цикл") 

    calculate_cpm_full(domain_tasks, domain_deps)

    # 4. ОБНОВЛЯЕМ ORM МОДЕЛИ
    # Создаем словарь для быстрого поиска
    calc_results = {t.id: t for t in domain_tasks}

    for db_task in db_tasks:
        res = calc_results.get(str(db_task.id))
        
        if res:
            db_task.early_start = proj_start + timedelta(hours=res.es)
            db_task.early_finish = proj_start + timedelta(hours=res.ef)
            db_task.late_start = proj_start + timedelta(hours=res.ls)
            db_task.late_finish = proj_start + timedelta(hours=res.lf)
            
            db_task.total_float = int(res.float)
            db_task.is_critical = res.is_critical

    # 5. Сохраняем всё одним махом
    db_session.commit()
    print("Даты проекта успешно рассчитаны и сохранены!")


# ==========================================
# 3. ТОЧКА ВХОДА (Для тестирования)
# ==========================================
if __name__ == "__main__":
    # Открываем сессию
    with SessionLocal() as db:
        try:
            repo = ProjectRepository(db)

            # --- Блок создания тестовых данных (симуляция работы пользователя) ---
            print("Создаем тестовый проект...")
            new_project = repo.create_project(name="Разработка Ганта")
            
            task1 = repo.create_task(new_project.id, name="Проектирование БД", duration_hours=2)
            task2 = repo.create_task(new_project.id, name="Написание API", duration_hours=3)
            task3 = repo.create_task(new_project.id, name="Фронтенд", duration_hours=1)

            # Создаем связи (через объект сессии напрямую для простоты теста)
            from models import Dependency as OrmDependency
            dep1 = OrmDependency(project_id=new_project.id, predecessor_id=task1.id, follower_id=task2.id, type='FS')
            db.add_all([dep1])
            db.flush()
            plan_project_schedule(new_project.id, db)
        except ValueError as e:
            # Сюда мы попадем, если find_cycle вернул True
            print(f"Остановка расчетов: {e}")
            db.rollback() 
            print("База данных возвращена в исходное состояние.")
            
        except Exception as e:
            db.rollback()
            print(f"Непредвиденная ошибка: {e}")
            
        try:
            db.refresh(new_project)
            print(f"Результат: Проект '{new_project.name}' сохранился в базе. {task1.late_finish}")
        except:
            print("Результат: В базе ничего не сохранилось.")

