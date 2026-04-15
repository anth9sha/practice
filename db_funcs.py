from sqlalchemy.orm import Session
from sqlalchemy import select
from models import Project, Task, Dependency
import uuid

class ProjectRepository:
    def __init__(self, session: Session):
        self.session = session

    # --- Создание ---
    def create_project(self, name: str, settings: dict = None) -> Project:
        project = Project(name=name)
        if settings:
            project.settings = settings
        self.session.add(project)
        self.session.flush()
        self.session.refresh(project)
        return project

    def create_task(self, project_id: uuid.UUID, name: str, duration_hours: float) -> Task:
        task = Task(project_id=project_id, name=name, duration_hours=duration_hours)
        self.session.add(task)
        self.session.flush()
        self.session.refresh(task)
        return task

    # --- Чтение ---
    def get_project_with_tasks(self, project_id: uuid.UUID) -> Project:
        # Получаем проект. Благодаря relationships, задачи подтянутся (lazy load или можно настроить eager load)
        stmt = select(Project).where(Project.id == project_id)
        return self.session.scalars(stmt).first()

    def get_tasks_by_project(self, project_id: uuid.UUID) -> list[Task]:
        stmt = select(Task).where(Task.project_id == project_id)
        return list(self.session.scalars(stmt).all())

    def get_dependencies_by_project(self, project_id: uuid.UUID) -> list[Dependency]:
        stmt = select(Dependency).where(Dependency.project_id == project_id)
        return list(self.session.scalars(stmt).all())

    # --- Обновление по результатам алгоритма CPM ---
    def update_tasks_cpm(self, db_tasks: list[Task], calculated_domain_tasks: list) -> None:
        # Создаем словарь для быстрого поиска рассчитанных задач по ID
        calc_dict = {t.id: t for t in calculated_domain_tasks}

        for db_task in db_tasks:
            calc_task = calc_dict.get(db_task.id)
            if calc_task:
                # ВАЖНО: Твой алгоритм считает в часах (int/float), 
                # а в БД у нас timestamp. 
                # Пока что сохраняем float в total_float и флаг критичности.
                # Даты (early_start) нужно будет вычислять прибавляя часы к дате старта проекта.
                
                db_task.total_float = calc_task.float
                db_task.is_critical = calc_task.is_critical
                
                # Пример простейшего маппинга дат (без учета календаря выходных):
                # if project_start_date:
                #    db_task.early_start = project_start_date + timedelta(hours=calc_task.es)
                #    db_task.early_finish = project_start_date + timedelta(hours=calc_task.ef)
                
        self.session.commit()