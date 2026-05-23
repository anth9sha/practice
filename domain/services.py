from datetime import datetime, timedelta
from collections import deque
from typing import List
from domain.models import Project, Task, Dependency

def parse_hour(time_value) -> int:
    """Преобразует '09:00' или число в целое число часов."""
    if isinstance(time_value, str) and ":" in time_value:
        return int(time_value.split(":")[0])
    return int(time_value)


def get_finish_date(start_date: datetime, duration_hours: float, holidays: set, project_settings: dict) -> datetime:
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


def get_start_date(finish_date: datetime, duration_hours: float, holidays: set, project_settings: dict) -> datetime:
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


def find_cycle(tasks: List[Task], dependencies: List[Dependency]) -> bool:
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


def topological_sort(tasks: List[Task], dependencies: List[Dependency]) -> List[Task]:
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


def calculate_project_schedule(project: Project) -> None:
    """Расчет CPM расписания проекта. Изменяет внутренние доменные сущности."""
    tasks = project.tasks
    dependencies = project.dependencies
    proj_start = project.start_date
    holidays_set = project.get_holidays_set()
    settings = project.settings

    if find_cycle(tasks, dependencies):
        raise ValueError("Обнаружен цикл в зависимостях.")

    sorted_tasks = topological_sort(tasks, dependencies)

    # ПРЯМОЙ ПРОХОД (Ранние сроки)
    for task in sorted_tasks:
        incoming = [d for d in dependencies if d.follower_id == task.id]

        if not incoming:
            task.early_start = task.early_start or proj_start
        else:
            options = []
            for d in incoming:
                pred = next((t for t in sorted_tasks if t.id == d.predecessor_id), None)
                if not pred:
                    continue
                
                lag_delta = timedelta(hours=d.lag_hours)
                duration_delta = timedelta(hours=task.duration_hours)

                if d.type == 'FS':
                    options.append(pred.early_finish + lag_delta)
                elif d.type == 'SS':
                    options.append(pred.early_start + lag_delta)
                elif d.type == 'FF':
                    options.append(pred.early_finish + lag_delta - duration_delta)
                elif d.type == 'SF':
                    options.append(pred.early_start + lag_delta - duration_delta)

            task.early_start = max(options) if options else proj_start

        task.early_finish = get_finish_date(task.early_start, task.duration_hours, holidays_set, settings)

    project_finish = max((t.early_finish for t in sorted_tasks), default=proj_start)

    # ОБРАТНЫЙ ПРОХОД (Поздние сроки и резервы)
    for task in reversed(sorted_tasks):
        outgoing = [d for d in dependencies if d.predecessor_id == task.id]

        if not outgoing:
            task.late_finish = project_finish
        else:
            options = []
            for d in outgoing:
                foll = next((t for t in sorted_tasks if t.id == d.follower_id), None)
                if not foll:
                    continue
                
                lag_delta = timedelta(hours=d.lag_hours)
                duration_delta = timedelta(hours=task.duration_hours)

                if d.type == 'FS':
                    options.append(foll.late_start - lag_delta)
                elif d.type == 'SS':
                    options.append(foll.late_start - lag_delta + duration_delta)
                elif d.type == 'FF':
                    options.append(foll.late_finish - lag_delta)
                elif d.type == 'SF':
                    options.append(foll.late_finish - lag_delta + duration_delta)

            task.late_finish = min(options) if options else project_finish

        task.late_start = get_start_date(task.late_finish, task.duration_hours, holidays_set, settings)
        
        diff = task.late_finish - task.early_finish
        task.total_float = diff.total_seconds() / 3600
        task.is_critical = (task.total_float <= 0.001)