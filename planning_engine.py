import uuid
from datetime import datetime, timedelta
from collections import deque
from database import SessionLocal
from db_funcs import ProjectRepository
from models import Dependency as OrmDependency
import uuid
from datetime import datetime

# Предполагается, что эти модули у вас уже есть
# from database import SessionLocal, engine
# from models import Base, Project as OrmProject
# from db_funcs import ProjectRepository

class Task:
    def __init__(self, id, duration):
        self.id = id
        self.duration = duration
        self.es = None
        self.ef = None
        self.ls = None
        self.lf = None
        self.float = 0
        self.is_critical = False


class Dependency:
    def __init__(self, pred_id, foll_id, type='FS', lag=0):
        self.predecessor_id = pred_id
        self.follower_id = foll_id
        self.type = type
        self.lag = lag


def get_task_by_id(tasks, task_id):
    return next((t for t in tasks if t.id == task_id), None)

def parse_hour(time_value):
    #Преобразует '09:00' или 9 в целое число 9.
    if isinstance(time_value, str) and ":" in time_value:
        return int(time_value.split(":")[0])
    return int(time_value)


def get_finish_date(start_date, duration_hours, holidays, project_settings):
    # Теперь мы безопасно извлекаем часы
    work_start = parse_hour(project_settings['workingHours']['start'])
    work_end = parse_hour(project_settings['workingHours']['end'])

    current_date = start_date
    remaining_hours = float(duration_hours)

    while remaining_hours > 0:
        if current_date.weekday() >= 5 or current_date.date() in holidays:
            current_date = current_date.replace(hour=work_start, minute=0, second=0, microsecond=0) + timedelta(days=1)
            continue

        if current_date.hour < work_start:
            current_date = current_date.replace(hour=work_start, minute=0, second=0, microsecond=0)

        hours_left_today = work_end - current_date.hour

        if hours_left_today <= 0:
            current_date = current_date.replace(hour=work_start, minute=0, second=0, microsecond=0) + timedelta(days=1)
            continue

        work_to_do = min(remaining_hours, hours_left_today)
        remaining_hours -= work_to_do
        current_date += timedelta(hours=work_to_do)

    return current_date


def get_start_date(finish_date, duration_hours, holidays, project_settings):
    work_start = parse_hour(project_settings['workingHours']['start'])
    work_end = parse_hour(project_settings['workingHours']['end'])

    current_date = finish_date
    remaining_hours = float(duration_hours)

    while remaining_hours > 0:
        if current_date.weekday() >= 5 or current_date.date() in holidays:
            current_date = (current_date - timedelta(days=1)).replace(hour=work_end, minute=0, second=0, microsecond=0)
            continue

        if current_date.hour > work_end:
            current_date = current_date.replace(hour=work_end, minute=0, second=0, microsecond=0)
        elif current_date.hour <= work_start:
            current_date = (current_date - timedelta(days=1)).replace(hour=work_end, minute=0, second=0, microsecond=0)
            continue

        hours_available_today = current_date.hour - work_start
        work_to_do = min(remaining_hours, hours_available_today)
        remaining_hours -= work_to_do
        current_date -= timedelta(hours=work_to_do)

    return current_date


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


def topological_sort(tasks, dependencies):
    adj = {t.id: [] for t in tasks}
    in_degree = {t.id: 0 for t in tasks}

    for d in dependencies:
        if d.predecessor_id in adj and d.follower_id in in_degree:
            adj[d.predecessor_id].append(d.follower_id)
            in_degree[d.follower_id] += 1

    queue = deque([t_id for t_id in in_degree if in_degree[t_id] == 0])
    sorted_ids = []

    while queue:
        u_id = queue.popleft()
        sorted_ids.append(u_id)

        for v_id in adj[u_id]:
            in_degree[v_id] -= 1
            if in_degree[v_id] == 0:
                queue.append(v_id)

    if len(sorted_ids) != len(tasks):
        raise ValueError("Цикл обнаружен при сортировке!")

    task_map = {t.id: t for t in tasks}
    return [task_map[t_id] for t_id in sorted_ids]


def calculate_cpm_full(sorted_tasks, dependencies, proj_start, holidays_set, settings):
    # Исправлено: Даты считаются строго через datetime, а не через 0/float

    # --- ПРЯМОЙ ПРОХОД ---
    for task in sorted_tasks:
        incoming = [d for d in dependencies if d.follower_id == task.id]

        if not incoming:
            task.es = proj_start
        else:
            options = []
            for d in incoming:
                pred = get_task_by_id(sorted_tasks, d.predecessor_id)
                # Лаг добавляем через timedelta, так как оперируем датами
                lag_delta = timedelta(hours=d.lag)
                duration_delta = timedelta(hours=task.duration)

                if d.type == 'FS':
                    options.append(pred.ef + lag_delta)
                elif d.type == 'SS':
                    options.append(pred.es + lag_delta)
                elif d.type == 'FF':
                    options.append(pred.ef + lag_delta - duration_delta)
                elif d.type == 'SF':
                    options.append(pred.es + lag_delta - duration_delta)

            task.es = max(options) if options else proj_start

        task.ef = get_finish_date(task.es, task.duration, holidays_set, settings)

    project_finish = max((t.ef for t in sorted_tasks), default=proj_start)

    # --- ОБРАТНЫЙ ПРОХОД ---
    for task in reversed(sorted_tasks):
        outgoing = [d for d in dependencies if d.predecessor_id == task.id]

        if not outgoing:
            task.lf = project_finish
        else:
            options = []
            for d in outgoing:
                foll = get_task_by_id(sorted_tasks, d.follower_id)
                lag_delta = timedelta(hours=d.lag)
                duration_delta = timedelta(hours=task.duration)

                if d.type == 'FS':
                    options.append(foll.ls - lag_delta)
                elif d.type == 'SS':
                    options.append(foll.ls - lag_delta + duration_delta)
                elif d.type == 'FF':
                    options.append(foll.lf - lag_delta)
                elif d.type == 'SF':
                    options.append(foll.lf - lag_delta + duration_delta)

            task.lf = min(options) if options else project_finish

        task.ls = get_start_date(task.lf, task.duration, holidays_set, settings)

        # Исправлено: Расчет резерва через total_seconds()
        diff = task.lf - task.ef
        task.float = diff.total_seconds() / 3600
        task.is_critical = (task.float <= 0.001)

    return sorted_tasks


def plan_project_schedule(project_id: uuid.UUID, db_session):
    repo = ProjectRepository(db_session)

    # Подготовка данных
    db_project = repo.get_project_with_tasks(project_id)
    db_tasks = repo.get_tasks_by_project(project_id)
    db_deps = repo.get_dependencies_by_project(project_id)

    proj_start = db_project.start_date or datetime.now()

    # Безопасное получение настроек из ORM-модели (замените на свои, если они хранятся иначе)
    holidays_set = {ex.exception_date for ex in getattr(db_project, 'calendar_exceptions', [])}
    settings = getattr(db_project, 'settings', {'workingHours': {'start': 9, 'end': 18}})

    domain_tasks = [Task(id=str(t.id), duration=float(t.duration_hours)) for t in db_tasks]
    domain_deps = [
        Dependency(
            pred_id=str(d.predecessor_id),
            foll_id=str(d.follower_id),
            type=d.type,
            lag=float(d.lag_hours)
        ) for d in db_deps
    ]

    # 1. Проверяем на циклы
    if find_cycle(domain_tasks, domain_deps):
        raise ValueError("Ошибка: Обнаружен цикл в зависимостях.")

    # 2. Сортируем
    # Важно: перезаписываем domain_tasks отсортированным списком
    sorted_tasks = topological_sort(domain_tasks, domain_deps)

    # 3. Считаем основные даты (Прямой и Обратный проход)
    calculate_cpm_full(sorted_tasks, domain_deps, proj_start, holidays_set, settings)

    # 4. ОБНОВЛЯЕМ ORM МОДЕЛИ
    calc_results = {t.id: t for t in sorted_tasks}

    for db_task in db_tasks:
        res = calc_results.get(str(db_task.id))
        if res:
            # Даты уже являются объектами datetime, дополнительный timedelta не нужен
            db_task.early_start = res.es
            db_task.early_finish = res.ef
            db_task.late_start = res.ls
            db_task.late_finish = res.lf

            db_task.total_float = int(res.float)
            db_task.is_critical = res.is_critical

    # 5. Сохраняем
    db_session.commit()
    print("Даты проекта успешно рассчитаны и сохранены!")