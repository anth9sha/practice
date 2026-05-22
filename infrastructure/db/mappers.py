from domain import models as domain_models
from infrastructure.db import models as orm_models

def map_orm_to_domain(orm_proj: orm_models.Project) -> domain_models.Project:
    """Преобразует ORM-модель со связями в чистый Доменный Агрегат."""
    domain_tasks = [
        domain_models.Task(
            id=t.id,
            name=t.name,
            duration_hours=float(t.duration_hours) if t.duration_hours else 0.0,
            parent_id=t.parent_id,
            early_start=t.early_start,
            early_finish=t.early_finish,
            late_start=t.late_start,
            late_finish=t.late_finish,
            total_float=t.total_float or 0,
            is_critical=t.is_critical or False
        ) for t in orm_proj.tasks
    ]

    domain_deps = [
        domain_models.Dependency(
            id=d.id,
            predecessor_id=d.predecessor_id,
            follower_id=d.follower_id,
            type=d.type,
            lag_hours=float(d.lag_hours) if d.lag_hours else 0.0
        ) for d in orm_proj.dependencies
    ]

    domain_cal_exc = [
        domain_models.CalendarException(
            id=ce.id,
            exception_date=ce.exception_date,
            is_working=ce.is_working or False
        ) for ce in orm_proj.calendar_exceptions
    ]

    return domain_models.Project(
        id=orm_proj.id,
        name=orm_proj.name,
        start_date=orm_proj.start_date,
        settings=orm_proj.settings,
        tasks=domain_tasks,
        dependencies=domain_deps,
        calendar_exceptions=domain_cal_exc
    )

def update_orm_from_domain(domain_proj: domain_models.Project, orm_proj: orm_models.Project) -> None:
    """Переносит расчетные данные из Доменного Агрегата обратно в ORM-модели."""
    # Собираем словарь доменных задач для быстрого поиска
    domain_tasks_dict = {t.id: t for t in domain_proj.tasks}
    
    for orm_task in orm_proj.tasks:
        dom_task = domain_tasks_dict.get(orm_task.id)
        if dom_task:
            # Обновляем только расчетные поля (CPM)
            orm_task.early_start = dom_task.early_start
            orm_task.early_finish = dom_task.early_finish
            orm_task.late_start = dom_task.late_start
            orm_task.late_finish = dom_task.late_finish
            orm_task.total_float = int(dom_task.total_float)
            orm_task.is_critical = dom_task.is_critical