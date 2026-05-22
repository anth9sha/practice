import uuid
import random
import time
from domain.models import Project, Task, Dependency
from domain.services import calculate_project_schedule

def generate_massive_project(num_tasks: int) -> Project:
    print(f"Генерация проекта на {num_tasks} задач...")
    project = Project(id=uuid.uuid4(), name="High Load Project")
    
    tasks = []
    for i in range(num_tasks):
        tasks.append(Task(id=uuid.uuid4(), name=f"Task {i}", duration_hours=random.randint(4, 40)))
    
    dependencies = []
    # Секрет генерации графа без циклов: задача может зависеть только от задач с МЕНЬШИМ индексом
    for i in range(1, num_tasks):
        # Каждая задача зависит от 1 до 3 предыдущих
        num_deps = random.randint(1, min(3, i))
        predecessors = random.sample(tasks[:i], num_deps)
        
        for pred in predecessors:
            dependencies.append(Dependency(
                id=uuid.uuid4(), 
                predecessor_id=pred.id, 
                follower_id=tasks[i].id,
                type=random.choice(['FS', 'SS', 'FF', 'SF']) # Тестируем разные типы связей
            ))
            
    project.tasks = tasks
    project.dependencies = dependencies
    print(f"Сгенерировано: {len(tasks)} задач, {len(dependencies)} связей.")
    return project

def run_load_test():
    project = generate_massive_project(320)
    
    print("Запуск алгоритма расчета расписания (CPM)...")
    start_time = time.perf_counter()
    
    calculate_project_schedule(project)
    
    end_time = time.perf_counter()
    execution_time = (end_time - start_time) * 1000
    print(f"Расчет завершен успешно! Время выполнения: {execution_time:.2f} мс")

if __name__ == "__main__":
    run_load_test()
    # Можешь попробовать вызвать run_load_test() с 5000 или 10000 задач
