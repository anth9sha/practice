import uuid
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from domain.interfaces import IProjectRepository
from domain.models import Project as DomainProject
from infrastructure.db.models import Project as OrmProject
from infrastructure.db.mappers import map_orm_to_domain, update_orm_from_domain

class SqlAlchemyProjectRepository(IProjectRepository):
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, project_id: uuid.UUID) -> DomainProject:
        # Используем selectinload для жадной загрузки (eager loading) связанных коллекций,
        # чтобы избежать N+1 запросов при маппинге.
        stmt = (
            select(OrmProject)
            .where(OrmProject.id == project_id)
            .options(
                selectinload(OrmProject.tasks),
                selectinload(OrmProject.dependencies),
                selectinload(OrmProject.calendar_exceptions)
            )
        )
        orm_project = self.session.scalars(stmt).first()
        
        if not orm_project:
            raise ValueError(f"Проект с ID {project_id} не найден в базе данных.")
            
        return map_orm_to_domain(orm_project)

    def save(self, project: DomainProject) -> None:
        # Получаем ORM-объект из текущей сессии
        stmt = (
            select(OrmProject)
            .where(OrmProject.id == project.id)
            .options(selectinload(OrmProject.tasks))
        )
        orm_project = self.session.scalars(stmt).first()
        
        if orm_project:
            # Мутируем ORM-объект новыми данными из домена
            update_orm_from_domain(project, orm_project)
            # Внимание: мы НЕ делаем self.session.commit() здесь!
            # Управление транзакцией — это ответственность Прикладного слоя (Use Cases).