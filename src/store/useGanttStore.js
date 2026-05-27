import { create } from 'zustand'
import { ViewMode } from 'gantt-task-react'

const API = 'http://localhost:8000'

export const useGanttStore = create((set, get) => ({

  projects: [],
  currentProjectId: null,
  tasks: [],
  recommendations: [], 
  viewMode: ViewMode.Day,
  selectedTaskId: null,
  calendarExceptions: [],
  undoStack: [],
  redoStack: [],

   deleteTask: (id) => set((state) => ({
    taskHistory: [...state.taskHistory, state.tasks], 
    tasks: state.tasks.filter(t => t.id !== id),
    selectedTaskId: null 
  })),

  fetchProjects: async () => {
    const res = await fetch(`${API}/projects`)
    const data = await res.json()
    set({ projects: data, currentProjectId: data[0]?.id || null })
    if (data[0]) get().fetchProject(data[0].id)
  },

  fetchRecommendations: async (projectId) => {
    try {
      const res = await fetch(`${API}/projects/${projectId}/recommendations`);
      if (res.ok) {
        const data = await res.json();
        console.log("=== ОТВЕТ РЕКОМЕНДАТЕЛЬНОЙ СИСТЕМЫ ===", data);
        set({ recommendations: data }); 
      } else {
        console.error("Сервер вернул ошибку при загрузке рекомендаций");
      }
    } catch (error) {
      console.error("Не удалось подключиться к эндпоинту рекомендаций:", error);
    }
  },

  addProject: async (projectData) => {
    const res = await fetch(`${API}/projects`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: projectData.name,
        settings: {
          workDays: projectData.workDays,
          workingHours: { start: projectData.startTime, end: projectData.endTime }
        }
      })
    })
    const newProject = await res.json()
    set((state) => ({ projects: [...state.projects, newProject], currentProjectId: newProject.id }))
    get().fetchProject(newProject.id)
  },

  deleteProject: async (projectId) => {
    await fetch(`${API}/projects/${projectId}`, { method: 'DELETE' })
    set((state) => {
      const remaining = state.projects.filter(p => p.id !== projectId)
      return { projects: remaining, currentProjectId: remaining[0]?.id || null, tasks: [] }
    })
  },

  setCurrentProject: (id) => {
    set({ currentProjectId: id, selectedTaskId: null })
    get().fetchProject(id)
  },

  fetchProject: async (projectId) => {
    try {
    const res = await fetch(`${API}/projects/${projectId}`)
    const data = await res.json()
    set((state) => ({
      tasks: data.tasks.map(t => ({ ...t, project_id: projectId })),
      projects: state.projects.map(p => p.id === projectId ? { ...p, settings: data.settings } : p)
    }))
    await get().fetchRecommendations(projectId);
  }
    catch (error) {
      console.error("Ошибка загрузки данных проекта:", error)
    }
  },

  addTask: async (data) => {
    const projectId = get().currentProjectId
    let createdTaskId = null

    await get()._execute({
      execute: async () => {
        const res = await fetch(`${API}/projects/${projectId}/tasks`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ name: data.name, duration_hours: data.duration_hours, color: data.color || '#1976d2' })
        })
        const newTask = await res.json()
        createdTaskId = newTask.id

        if (data.dependencies && data.dependencies.length > 0) {
          for (const dep of data.dependencies) {
            const depRes = await fetch(`${API}/projects/${projectId}/dependencies`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ predecessor_id: dep.targetId, follower_id: newTask.id, type: dep.type, lag_hours: 0 })
            })
            if (!depRes.ok) {
              const err = await depRes.json()
              alert(err.detail)
              // удаляем только что созданную задачу — она не нужна без корректных зависимостей
              await fetch(`${API}/tasks/${newTask.id}`, { method: 'DELETE' })
              await get().runSchedule(projectId)
              return
            }
          }
        }
      await get().runSchedule(projectId)
      },
      undo: async () => {
        if (createdTaskId) {
          await fetch(`${API}/tasks/${createdTaskId}`, { method: 'DELETE' })
          await get().runSchedule(projectId)
        }
      }
    })
  },

  updateTask: async (updatedTask) => {
    const projectId = get().currentProjectId
    const previousTask = get().tasks.find(t => t.id === updatedTask.id)

    await get()._execute({
      execute: async () => {
        await fetch(`${API}/tasks/${updatedTask.id}`, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ name: updatedTask.name, duration_hours: updatedTask.duration_hours, color: updatedTask.color })
        })

        await fetch(`${API}/projects/${projectId}/dependencies?follower_id=${updatedTask.id}`, { method: 'DELETE' })

        if (updatedTask.dependencies && updatedTask.dependencies.length > 0) {
          for (const dep of updatedTask.dependencies) {
            const depRes = await fetch(`${API}/projects/${projectId}/dependencies`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ predecessor_id: dep.targetId, follower_id: updatedTask.id, type: dep.type, lag_hours: 0 })
            })
            if (!depRes.ok) {
              const err = await depRes.json()
              alert(err.detail)
              await get().runSchedule(projectId)
              return
            }
          }
        }
        await get().runSchedule(projectId)
      },
      undo: async () => {
        if (!previousTask) return
        await fetch(`${API}/tasks/${previousTask.id}`, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ name: previousTask.name, duration_hours: previousTask.duration_hours, color: previousTask.color })
        })
        await get().runSchedule(projectId)
      }
    })
  },

  deleteTask: async (taskId) => {
    const projectId = get().currentProjectId
    const taskToDelete = get().tasks.find(t => t.id === taskId)

    await get()._execute({
      execute: async () => {
        await fetch(`${API}/tasks/${taskId}`, { method: 'DELETE' })
        await get().runSchedule(projectId)
      },
      undo: async () => {
        if (!taskToDelete) return
        const res = await fetch(`${API}/projects/${projectId}/tasks`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ name: taskToDelete.name, duration_hours: taskToDelete.duration_hours, color: taskToDelete.color })
        })
        await get().runSchedule(projectId)
      }
    })
  },

  runSchedule: async (projectId) => {
    await fetch(`${API}/projects/${projectId}/schedule`, { method: 'POST' })
    await get().fetchProject(projectId)
    await get().fetchProject(projectId)
  },

  optimizeProjectSchedule: async (projectId) => {
    try {
      const res = await fetch(`${API}/projects/${projectId}/schedule?optimize=true`, { method: 'POST' })
      if (!res.ok) throw new Error("Ошибка сервера при оптимизации")

      await get().fetchProject(projectId)
      await get().fetchRecommendations(projectId);

      set({ undoStack: [], redoStack: [] })
    } catch (error) {
      console.error("Не удалось оптимизировать расписание:", error);
    }
  },

  moveTaskStart: async (taskId, newStart) => {
    const projectId = get().currentProjectId
    const tasks = get().tasks

    const task = tasks.find(t => t.id === taskId)
    if (!task || !task.early_start) return

    const oldStart = new Date(task.early_start).getTime()
    const newStartTime = new Date(newStart).getTime()
    const deltaMs = newStartTime - oldStart
    if (deltaMs === 0) return

    const getFollowers = (id, visited = new Set()) => {
      if (visited.has(id)) return visited
      visited.add(id)
      tasks.forEach(t => {
        if (t.dependencies && t.dependencies.some(d => d.targetId === id)) {
          getFollowers(t.id, visited)
        }
      })
      return visited
    }

    const chainIds = [...getFollowers(taskId)]

    const previousStarts = chainIds.map(id => {
      const t = tasks.find(t => t.id === id)
      return { id, early_start: t?.early_start }
    })

    await get()._execute({
      execute: async () => {
        await Promise.all(chainIds.map(async (id) => {
          const t = tasks.find(t => t.id === id)
          if (!t || !t.early_start) return
          const newEarlyStart = new Date(new Date(t.early_start).getTime() + deltaMs).toISOString()
          await fetch(`${API}/tasks/${id}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ early_start: newEarlyStart })
          })
        }))
        await get().runSchedule(projectId)
      },
      undo: async () => {
        await Promise.all(previousStarts.map(async ({ id, early_start }) => {
          if (!early_start) return
          await fetch(`${API}/tasks/${id}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ early_start })
          })
        }))
        await get().runSchedule(projectId)  
        await get().fetchRecommendations(projectId);
      }
    })
  },

  toggleException: (date) => set((state) => {
    const dateStr = date.toDateString()
    const exists = state.calendarExceptions.includes(dateStr)
    return {
      calendarExceptions: exists
        ? state.calendarExceptions.filter(d => d !== dateStr)
        : [...state.calendarExceptions, dateStr]
    }
  }),

  _execute: async (command) => {
    await command.execute()
    set(state => ({
      undoStack: [...state.undoStack, command],
      redoStack: []
    }))
  },

  undo: async () => {
    const { undoStack } = get()
    if (undoStack.length === 0) return
    const command = undoStack[undoStack.length - 1]
    await command.undo()
    set(state => ({
      undoStack: state.undoStack.slice(0, -1),
      redoStack: [...state.redoStack, command]
    }))
  },

  redo: async () => {
    const { redoStack } = get()
    if (redoStack.length === 0) return
    const command = redoStack[redoStack.length - 1]
    await command.execute()
    set(state => ({
      redoStack: state.redoStack.slice(0, -1),
      undoStack: [...state.undoStack, command]
    }))
  },

  setTasks: (tasks) => set({ tasks }),
  setViewMode: (mode) => set({ viewMode: mode }),
  setSelectedTask: (id) => set({ selectedTaskId: id }),
}))