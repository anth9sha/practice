import uuid
from sqlalchemy.orm import Session
from domain.interfaces import IProjectRepository
from domain.services import calculate_project_schedule
from collections import deque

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
        
    def get_project_recommendations(self, project_id: uuid.UUID) -> list[dict]:
        """Анализирует граф проекта и возвращает список рекомендаций."""
        project = self.repository.get_by_id(project_id)
        if not project:
            return []
            
        tasks = project.tasks
        dependencies = project.dependencies
        settings = project.settings

        recommendations = []

        try:
            from domain.services import parse_hour
            work_start = parse_hour(settings['workingHours']['start'])
            work_end = parse_hour(settings['workingHours']['end'])
            hours_per_workday = max(1.0, float(work_end - work_start))
        except Exception:
            hours_per_workday = 8.0 

      
        incoming_counts = {t.id: 0 for t in tasks}
        outgoing_counts = {t.id: 0 for t in tasks}
        for d in dependencies:
            if d.follower_id in incoming_counts:
                incoming_counts[d.follower_id] += 1
            if d.predecessor_id in outgoing_counts:
                outgoing_counts[d.predecessor_id] += 1

        for task in tasks:
            total_connections = incoming_counts.get(task.id, 0) + outgoing_counts.get(task.id, 0)
            
            # 1. Узкое место
            if task.is_critical and total_connections >= 3:
                recommendations.append({
                    "type": "danger",
                    "task_name": task.name,
                    "text": f"«Задача '{task.name}' является узким местом» — она критическая и связывает {total_connections} задач."
                })
            # 2. Сдвинет весь проект
            elif task.is_critical:
                recommendations.append({
                    "type": "warning",
                    "task_name": task.name,
                    "text": f"«Увеличение длительности задачи '{task.name}' сдвинет весь проект» — задача находится на критическом пути."
                })
            # 3. Можно задержать
            elif not task.is_critical and task.total_float and task.total_float > 0:
                float_days = round(task.total_float / hours_per_workday, 1)
                recommendations.append({
                    "type": "success",
                    "task_name": task.name,
                    "text": f"«Можно задержать задачу '{task.name}' без влияния на сроки» — резерв {round(task.total_float, 1)} ч. (~{float_days} раб. дн.)."
                })

       
        direct_successors = {t.id: set() for t in tasks}
        for d in dependencies:
            if d.predecessor_id in direct_successors:
                direct_successors[d.predecessor_id].add(d.follower_id)

        for u in tasks:
            for v in direct_successors.get(u.id, set()):
                queue = deque([w for w in direct_successors.get(u.id, set()) if w != v])
                visited = set(queue)
                is_redundant = False
                
                while queue:
                    curr = queue.popleft()
                    if curr == v:
                        is_redundant = True
                        break
                    for nxt in direct_successors.get(curr, set()):
                        if nxt not in visited:
                            visited.add(nxt)
                            queue.append(nxt)
                
                if is_redundant:
                    pred_name = u.name
                    foll_name = next((t.name for t in tasks if t.id == v), "Неизвестно")
                    recommendations.append({
                        "type": "info",
                        "task_name": f"{pred_name} -> {foll_name}",
                        "text": f"«Обнаружена избыточная зависимость» между '{pred_name}' и '{foll_name}'. Связь дублируется через другие задачи."
                    })

        return recommendations