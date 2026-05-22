import uuid
from abc import ABC, abstractmethod
from domain.models import Project

class IProjectRepository(ABC):
    @abstractmethod
    def get_by_id(self, project_id: uuid.UUID) -> Project:
        pass

    @abstractmethod
    def save(self, project: Project) -> None:
        pass