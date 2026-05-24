import uuid
from sqlalchemy.orm import Session
from domain.interfaces import IProjectRepository
from domain.services import calculate_project_schedule

class ProjectSchedulingService:
    def __init__(self, repository: IProjectRepository, session: Session):
        self.repository = repository
        self.session = session

    def calculate_and_save_schedule(self, project_id: uuid.UUID, optimize: bool = False) -> tuple[bool, str]:
        """Сценарий использования: Получение Агрегата, вычисление расписания и коммит."""
        try:
            project = self.repository.get_by_id(project_id)
            calculate_project_schedule(project, optimize=optimize)
            self.repository.save(project)
            self.session.commit()
            return True, "Расчет выполнен успешно"
        except ValueError as ve:
            self.session.rollback()
            return False, f"Ошибка бизнес-логики: {str(ve)}"
        except Exception as e:
            self.session.rollback()
            return False, f"Системная ошибка: {str(e)}"