import uuid
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from sqlalchemy import select
from infrastructure.db.database import SessionLocal
from infrastructure.db.repositories import SqlAlchemyProjectRepository
from infrastructure.db.models import Project as OrmProject, Task as OrmTask, Dependency as OrmDependency
from domain.services import find_cycle
from application.services import ProjectSchedulingService
from datetime import datetime

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class ProjectCreate(BaseModel):
    name: str
    settings: dict = {
        "workDays": [1, 2, 3, 4, 5],
        "workingHours": {"start": "09:00", "end": "18:00"}
    }
class ProjectUpdate(BaseModel):
    name: str
    settings: dict

class TaskCreate(BaseModel):
    name: str
    duration_hours: float
    color: str = '#1976d2'

class TaskUpdate(BaseModel):
    name: Optional[str] = None
    duration_hours: Optional[float] = None
    color: Optional[str] = None
    early_start: Optional[str] = None

@app.get("/projects")
def get_projects():
    with SessionLocal() as session:
        projects = session.scalars(select(OrmProject)).all()
        return [
            {"id": str(p.id), "name": p.name, "short": p.name[:2].upper(), "settings": p.settings}
            for p in projects
        ]

@app.get("/projects/{project_id}")
def get_project(project_id: str):
    with SessionLocal() as session:
        repo = SqlAlchemyProjectRepository(session)
        project = repo.get_by_id(uuid.UUID(project_id))
        deps = session.scalars(
            select(OrmDependency).where(OrmDependency.project_id == uuid.UUID(project_id))
        ).all()
        deps_by_follower = {}
        for d in deps:
            fid = str(d.follower_id)
            if fid not in deps_by_follower:
                deps_by_follower[fid] = []
            deps_by_follower[fid].append({"targetId": str(d.predecessor_id), "type": d.type})
        return {
            "id": str(project.id),
            "name": project.name,
            "settings": project.settings,
            "tasks": [
                {
                    "id": str(t.id),
                    "name": t.name,
                    "duration_hours": t.duration_hours,
                    "early_start": t.early_start.isoformat() if t.early_start else None,
                    "early_finish": t.early_finish.isoformat() if t.early_finish else None,
                    "late_start": t.late_start.isoformat() if t.late_start else None,
                    "late_finish": t.late_finish.isoformat() if t.late_finish else None,
                    "total_float": t.total_float,
                    "is_critical": t.is_critical,
                    "color": t.color or '#1976d2',
                    "dependencies": deps_by_follower.get(str(t.id), []),
                }
                for t in project.tasks
            ],
        }

@app.post("/projects")
def create_project(data: ProjectCreate):
    with SessionLocal() as session:
        project = OrmProject(id=uuid.uuid4(), name=data.name, settings=data.settings)
        session.add(project)
        session.commit()
        return {"id": str(project.id), "name": project.name, "short": project.name[:2].upper(), "settings": project.settings}

@app.delete("/projects/{project_id}")
def delete_project(project_id: str):
    with SessionLocal() as session:
        project = session.get(OrmProject, uuid.UUID(project_id))
        if not project:
            raise HTTPException(status_code=404, detail="Проект не найден")
        
        deps = session.scalars(select(OrmDependency).where(OrmDependency.project_id == uuid.UUID(project_id))).all()
        for d in deps:
            session.delete(d)
        tasks = session.scalars(select(OrmTask).where(OrmTask.project_id == uuid.UUID(project_id))).all()
        for t in tasks:
            session.delete(t)
            
        session.delete(project)
        session.commit()
        return {"ok": True}
    
@app.put("/projects/{project_id}/settings")
def update_project_settings(project_id: str, data: ProjectUpdate):
    print(f"DEBUG: Получены данные для обновления: {data.dict()}")
    with SessionLocal() as session:
        project = session.get(OrmProject, uuid.UUID(project_id))
        if not project:
            raise HTTPException(status_code=404, detail="Проект не найден")
        
        project.name = data.name
        project.settings = data.settings
        session.commit()
        
        repo = SqlAlchemyProjectRepository(session)
        service = ProjectSchedulingService(repo, session)
        service.calculate_and_save_schedule(uuid.UUID(project_id), optimize=True)
        
        return {"ok": True}

@app.post("/projects/{project_id}/tasks")
def create_task(project_id: str, data: TaskCreate):
    with SessionLocal() as session:
        task = OrmTask(id=uuid.uuid4(), project_id=uuid.UUID(project_id), name=data.name, duration_hours=data.duration_hours, color=data.color)
        session.add(task)
        session.commit()
        return {"id": str(task.id), "name": task.name, "duration_hours": float(task.duration_hours)}

@app.delete("/tasks/{task_id}")
def delete_task(task_id: str):
    with SessionLocal() as session:
        task = session.get(OrmTask, uuid.UUID(task_id))
        if not task:
            raise HTTPException(status_code=404, detail="Задача не найдена")
        session.delete(task)
        session.commit()
        return {"ok": True}

class DependencyCreate(BaseModel):
    predecessor_id: str
    follower_id: str
    type: str = "FS"  
    lag_hours: float = 0.0

@app.post("/projects/{project_id}/dependencies")
def create_dependency(project_id: str, data: DependencyCreate):
    with SessionLocal() as session:
        from infrastructure.db.models import Dependency as OrmDependency
        repo = SqlAlchemyProjectRepository(session)
        project = repo.get_by_id(uuid.UUID(project_id))

        from domain.models import Dependency as DomainDependency #создаем зависимость локально для проверки
        test_dep = DomainDependency(
            id=uuid.uuid4(),
            predecessor_id=uuid.UUID(data.predecessor_id),
            follower_id=uuid.UUID(data.follower_id),
            type=data.type,
            lag_hours=data.lag_hours
        )
        if find_cycle(project.tasks, project.dependencies + [test_dep]):
            raise HTTPException(status_code=400, detail="Циклическая зависимость невозможна")
        dep = OrmDependency(
            id=uuid.uuid4(),
            project_id=uuid.UUID(project_id),
            predecessor_id=uuid.UUID(data.predecessor_id),
            follower_id=uuid.UUID(data.follower_id),
            type=data.type,
            lag_hours=data.lag_hours
        )
        session.add(dep)
        session.commit()
        return {"ok": True}

@app.patch("/tasks/{task_id}")
def update_task(task_id: str, data: TaskUpdate):
    with SessionLocal() as session:
        task = session.get(OrmTask, uuid.UUID(task_id))
        if not task:
            raise HTTPException(status_code=404, detail="Задача не найдена")
        if data.name is not None:
            task.name = data.name
        if data.duration_hours is not None:
            task.duration_hours = data.duration_hours
        if data.color is not None:
            task.color = data.color
        if data.early_start is not None:
            task.early_start = datetime.fromisoformat(data.early_start.replace('Z', '+00:00'))  
        session.commit()
        return {"ok": True}

@app.delete("/projects/{project_id}/dependencies")
def delete_dependency(project_id: str, follower_id: str):
    with SessionLocal() as session:
        from infrastructure.db.models import Dependency as OrmDependency
        deps = session.scalars(
            select(OrmDependency).where(
                OrmDependency.project_id == uuid.UUID(project_id),
                OrmDependency.follower_id == uuid.UUID(follower_id)
            )
        ).all()
        for dep in deps:
            session.delete(dep)
        session.commit()
        return {"ok": True}

@app.get("/projects/{project_id}/recommendations")
def get_recommendations(project_id: str):
    with SessionLocal() as session:
        repo = SqlAlchemyProjectRepository(session)
        service = ProjectSchedulingService(repo, session)
        try:
            items = service.get_project_recommendations(uuid.UUID(project_id))
            return items
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

@app.post("/projects/{project_id}/schedule")
def run_schedule(project_id: str, optimize: bool = False):  
    with SessionLocal() as session:
        repo = SqlAlchemyProjectRepository(session)
        service = ProjectSchedulingService(repo, session)

        ok, msg = service.calculate_and_save_schedule(uuid.UUID(project_id), optimize=optimize)
        if not ok:
            raise HTTPException(status_code=400, detail=msg)
        return {"ok": True, "message": msg}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)