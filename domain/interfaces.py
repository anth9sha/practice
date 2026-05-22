import uuid
from abc import ABC, abstractmethod
from domain.models import Project

class IProjectRepository(ABC):
    """Абстрактный интерфейс репозитория проектов."""
    
    @abstractmethod
    def get_by_id(self, project_id: uuid.UUID) -> Project:
        """Получить доменный Агрегат проекта со всеми вложенными сущностями."""
        pass

    @abstractmethod
    def save(self, project: Project) -> None:
        """Сохранить изменения доменного Агрегата обратно в хранилище."""
        pass