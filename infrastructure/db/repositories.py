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
            raise ValueError(f"Проект с ID {project_id} не найден.")
        return map_orm_to_domain(orm_project)

    def save(self, project: DomainProject) -> None:
        stmt = (
            select(OrmProject)
            .where(OrmProject.id == project.id)
            .options(selectinload(OrmProject.tasks))
        )
        orm_project = self.session.scalars(stmt).first()
        if orm_project:
            update_orm_from_domain(project, orm_project)