import uuid
from sqlalchemy.orm import Session

from domain.interfaces import IProjectRepository
from domain.services import calculate_project_schedule

class ProjectSchedulingService:
    """Прикладной сервис для управления расписанием проекта."""
    
    def __init__(self, repository: IProjectRepository, session: Session):
        # Внедрение зависимостей (Dependency Injection)
        self.repository = repository
        self.session = session

    def calculate_and_save_schedule(self, project_id: uuid.UUID) -> tuple[bool, str]:
        """
        Главный сценарий (Use Case): Расчет расписания проекта.
        """
        try:
            # 1. Загрузка: Получаем чистый доменный агрегат со всеми связями
            project = self.repository.get_by_id(project_id)
            
            # 2. Бизнес-логика: Передаем агрегат в доменный сервис для мутации (расчет CPM)
            calculate_project_schedule(project)
            
            # 3. Сохранение: Перекладываем обновленные данные обратно в базу
            self.repository.save(project)
            
            # 4. Транзакция: Только если всё прошло успешно, фиксируем изменения в БД
            self.session.commit()
            
            return True, "Расчет выполнен успешно"
            
        except ValueError as ve:
            # Ошибки бизнес-правил (например, обнаружен цикл)
            self.session.rollback()
            return False, f"Ошибка логики: {str(ve)}"
        except Exception as e:
            # Непредвиденные системные ошибки
            self.session.rollback()
            return False, f"Системная ошибка: {str(e)}"