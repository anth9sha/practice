import { create } from 'zustand'
import { ViewMode } from 'gantt-task-react'

export const useGanttStore = create((set) => ({
  
  projects: [
    { id: 'p1', name: 'Проект 1', short: 'P1' },
    { id: 'p2', name: 'Проект 2', short: 'P2' }
  ],
  currentProjectId: 'p1', 
  
  viewMode: ViewMode.Day,
  selectedTaskId: null,
 
  tasks: [],

  setCurrentProject: (id) => set({ currentProjectId: id, selectedTaskId: null }),
  
addProject: (projectData) => set((state) => {
  const newId = crypto.randomUUID();
  const newProject = {
    id: newId,
    name: projectData.name,
    short: projectData.name.substring(0, 2).toUpperCase(),
    settings: {
      workingHours: {
        start: projectData.startTime, 
        end: projectData.endTime      
      },
      workDays: projectData.workDays 
    }
  };
  return {
    projects: [...state.projects, newProject],
    currentProjectId: newId
  };
}),

 calendarExceptions: [], 

  toggleException: (date) => set((state) => {
    const dateStr = date.toDateString(); 
    const exists = state.calendarExceptions.includes(dateStr);
    
    return {
      calendarExceptions: exists 
        ? state.calendarExceptions.filter(d => d !== dateStr) 
        : [...state.calendarExceptions, dateStr]
    };
  }),

  setTasks: (tasks) => set({ tasks }),
  
addTask: (data) => set((state) => ({
  tasks: [...state.tasks, { 
    ...data, 
    id: String(Math.random()), 
    project_id: state.currentProjectId,
    start: new Date(),
    is_critical: false 
  }]
})),

  updateTask: (updatedTask) => set((state) => ({
    tasks: state.tasks.map(t => t.id === updatedTask.id ? { ...t, ...updatedTask } : t)
  })),

  setViewMode: (mode) => set({ viewMode: mode }),
  setSelectedTask: (id) => set({ selectedTaskId: id }),
}))
