import React from 'react';
import { Gantt, ViewMode } from 'gantt-task-react';
import "gantt-task-react/dist/index.css";
import { useGanttStore } from './store/useGanttStore';
import { TaskModal } from './components/TaskModal';
import Calendar from 'react-calendar'; 
import 'react-calendar/dist/Calendar.css';
import './Calendar.css'; 
import { ProjectModal } from './components/ProjectModal';

// компонент таблицы деталей
const TaskDetailsTable = ({ task, onClose, onEdit, onDelete }) => (
  <div style={{ padding: '30px', background: '#252525', color: '#fff', height: '100%', overflowY: 'auto' }}>
    <button 
      onClick={onClose} 
      style={{ marginBottom: '20px', background: '#444', color: '#fff', border: 'none', padding: '8px 15px', borderRadius: '4px', cursor: 'pointer' }}
    >
      ← Вернуться к графику
    </button>
    
    <h2 style={{ borderBottom: '1px solid #444', paddingBottom: '10px' }}>Спецификация задачи</h2>
    
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginTop: '20px' }}>
      <div style={detailBoxStyle}><strong>Название:</strong> {task.name}</div>
      <div style={detailBoxStyle}><strong>Длительность:</strong> {task.duration_hours} ч.</div>
      <div style={detailBoxStyle}><strong>Ранний старт (ES):</strong> {task.early_start || 'Не рассчитано'}</div>
      <div style={detailBoxStyle}><strong>Ранний финиш (EF):</strong> {task.early_finish || 'Не рассчитано'}</div>
      <div style={detailBoxStyle}><strong>Поздний старт (LS):</strong> {task.late_start || 'Не рассчитано'}</div>
      <div style={detailBoxStyle}><strong>Поздний финиш (LF):</strong> {task.late_finish || 'Не рассчитано'}</div>
      <div style={detailBoxStyle}><strong>Резерв времени:</strong> {task.total_float || 0} ч.</div>
      <div style={detailBoxStyle}>
        <strong>Критичность:</strong> {task.is_critical ? <span style={{color: '#ff4d4f'}}>🔥 КРИТИЧЕСКАЯ</span> : '✅ В норме'}
      </div>
    </div>

    <div style={{ marginTop: '30px', display: 'flex', gap: '15px' }}>
      <button 
        onClick={() => onEdit(task)} 
        style={{ padding: '12px 24px', background: '#1976d2', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontWeight: 'bold', fontSize: '14px' }}
      >
       Редактировать задачу
      </button>
      
      <button 
        onClick={() => onDelete(task.id)} 
        style={{ padding: '12px 24px', background: '#f44336', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontWeight: 'bold', fontSize: '14px' }}
      >
       Удалить задачу
      </button>
    </div>
  </div>
);


const detailBoxStyle = { background: '#1a1a1a', padding: '15px', borderRadius: '6px', border: '1px solid #333' };

function App() {
  const { 
    projects, addProject, currentProjectId, setCurrentProject,
    tasks, addTask, updateTask, deleteTask,
    viewMode, setViewMode, 
    selectedTaskId, setSelectedTask, calendarExceptions, 
    toggleException,
    taskHistory, undo
  } = useGanttStore();

    React.useEffect(() => {
      fetchProjects();
    }, []);
  const [isModalOpen, setIsModalOpen] = React.useState(false);
  const [editingTask, setEditingTask] = React.useState(null);
  const [isProjectModalOpen, setIsProjectModalOpen] = React.useState(false);

  const currentProjectTasks = tasks.filter(t => t.project_id === currentProjectId);
  const handleSaveTask = (taskData) => {
    if (editingTask) {
      
      updateTask({ ...editingTask, ...taskData });
    } else {
      
      addTask(taskData);
    }
    setEditingTask(null); 
    setIsModalOpen(false); 
  };


  const handleAddProject = () => {
    setIsProjectModalOpen(true); 
  };

  const handleSaveProject = (projectData) => {
    addProject(projectData); 
    setIsProjectModalOpen(false);
  };

  const handleEditClick = (task) => {
    setEditingTask(task); 
    setIsModalOpen(true);
  };

React.useEffect(() => {
    const handleKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
        e.preventDefault(); 
        undo();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [undo]);

const calculateTaskEnd = (startDate, durationHours, exceptions, settings) => {
  let endDate = new Date(startDate);
  let remainingHours = durationHours;

  const startWork = parseInt(settings?.workingHours?.start || '9');
  const endWork = parseInt(settings?.workingHours?.end || '18');
  const workDays = settings?.workDays || [1, 2, 3, 4, 5];

  while (remainingHours > 0) {
    endDate.setTime(endDate.getTime() + 1 * 60 * 60 * 1000);
    
    const dateStr = endDate.toDateString();
    const dayOfWeek = endDate.getDay();
    const hour = endDate.getHours();

    const isWorkDay = workDays.includes(dayOfWeek);
    const isNotException = !exceptions.includes(dateStr);
    const isWorkHour = hour >= startWork && hour < endWork;

    if (isWorkDay && isNotException && isWorkHour) {
      remainingHours--;
    }
  }
  return endDate;
};



const ganttTasks = currentProjectTasks.map(t => {
  const currentProject = projects.find(p => p.id === currentProjectId);
  const settings = currentProject?.settings;

  let startDate = t.start ? new Date(t.start) : new Date();
  
  const startH = parseInt(settings?.workingHours?.start || '9');
  const endH = parseInt(settings?.workingHours?.end || '18');
  const workDays = settings?.workDays || [1, 2, 3, 4, 5];

  while (
    !workDays.includes(startDate.getDay()) || 
    calendarExceptions.includes(startDate.toDateString()) ||
    startDate.getHours() < startH || startDate.getHours() >= endH
  ) {
    startDate.setTime(startDate.getTime() + 1 * 60 * 60 * 1000);
  }

  const endDate = calculateTaskEnd(startDate, t.duration_hours, calendarExceptions, settings);
  const taskColor = t.color || '#1976d2';

    return {
      id: t.id,
      name: t.name,
      start: startDate,
      end: endDate,
      type: 'task',
      progress: 100,
      dependencies: t.dependencies ? t.dependencies.map(d => d.targetId) : [],
      styles: {
        backgroundColor: taskColor,
        progressColor: taskColor,
        backgroundSelectedColor: taskColor,
        progressSelectedColor: taskColor,
      },
    }
  })

  const selectedTask = tasks.find(t => t.id === selectedTaskId);
  const debounceTimer = React.useRef(null)

  const handleTaskChange = (task) => {
      const existingTask = tasks.find(t => t.id === task.id)
      if (!existingTask) return

      clearTimeout(debounceTimer.current)
      debounceTimer.current = setTimeout(() => {
          moveTaskStart(existingTask.id, task.start.toISOString())
        }, 100)
    }

  return (
    <div style={{ display: 'flex', height: '100vh', width: '100vw', backgroundColor: '#1a1a1a', color: '#fff', overflow: 'hidden', position: 'absolute', top: 0, left: 0, margin: 0, padding: 0}}>
      
    {/* левая панель проекта */}
    <aside style={{ 
      width: '70px', 
      minWidth: '70px', 
      background: '#111', 
      display: 'flex', 
      flexDirection: 'column', 
      alignItems: 'center', 
      paddingTop: '20px', 
      gap: '15px', 
      borderRight: '1px solid #333', 
      flexShrink: 0 
    }}>
        {projects.map(project => (
          <div 
            key={project.id}
            onClick={() => setCurrentProject(project.id)}
            style={{
              ...projectCircleStyle,
              backgroundColor: currentProjectId === project.id ? '#4CAF50' : '#333',
              borderColor: currentProjectId === project.id ? '#fff' : '#444'
            }}
            title={project.name}
          >
            {project.short}
          </div>
        ))}
        <button 
          onClick={handleAddProject}
          style={{ color: '#4CAF50', background: 'none', border: 'none', fontSize: '32px', cursor: 'pointer', marginTop: '10px' }}
        >
          +
        </button>
      </aside>

      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0 }}>
        
        <header style={{ padding: '15px 25px', borderBottom: '1px solid #333', display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: '#252525' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
            <h1 style={{ margin: 0, fontSize: '18px' }}>
               {projects.find(p => p.id === currentProjectId)?.name || 'Gantt Editor'}
            </h1>
            <select value={viewMode} onChange={(e) => setViewMode(e.target.value)} style={selectStyle}>
              <option value={ViewMode.Hour}>Часы</option>
              <option value={ViewMode.Day}>Дни</option>
              <option value={ViewMode.Week}>Неделя</option>
            </select>
          </div>
          {currentProjectId && (
            <div style={{ display: 'flex', gap: '10px' }}>
              <button 
                onClick={undo}
                disabled={taskHistory.length === 0}
                style={{ 
                  ...addButtonStyle, 
                  background: taskHistory.length === 0 ? '#444' : '#607d8b',
                  cursor: taskHistory.length === 0 ? 'not-allowed' : 'pointer',
                  opacity: taskHistory.length === 0 ? 0.6 : 1
                }}
                title="Отменить последнее действие (Ctrl+Z)"
              >
                ↩ Отменить
              </button>
              
              <button onClick={() => setIsModalOpen(true)} style={addButtonStyle}>
                + Добавить задачу
              </button>
            </div>
          )}
        </header>

        {/* контент */}
        <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
          <aside style={{ width: '300px', borderRight: '1px solid #333', padding: '15px', overflowY: 'auto', backgroundColor: '#252525' }}>
            <h4 style={{ 
              color: '#888', 
              marginBottom: '15px', 
              fontSize: '12px', 
              textTransform: 'uppercase',
              letterSpacing: '1px',
              fontWeight: '600',
              fontFamily: 'sans-serif' 
            }}>
              Задачи проекта
            </h4>
            {currentProjectTasks.length === 0 && <p style={{fontSize: '12px', color: '#555'}}>В этом проекте еще нет задач</p>}
            {currentProjectTasks.map(task => (
              <div 
                key={task.id} 
                onClick={() => setSelectedTask(task.id)}
                style={{ 
                  padding: '12px', marginBottom: '10px', background: '#1a1a1a', borderRadius: '4px', cursor: 'pointer',
                  borderLeft: `4px solid ${task.is_critical ? '#f44336' : '#2196F3'}`,
                  boxShadow: selectedTaskId === task.id ? '0 0 0 2px #4CAF50' : 'none'
                }}
              >
                <div style={{ fontWeight: 'bold', fontSize: '14px' }}>{task.name}</div>
                <div style={{ fontSize: '12px', color: '#888' }}>{task.duration_hours} ч.</div>
              </div>
            ))}
          </aside>

          <main style={{ flex: 1, backgroundColor: '#fff', position: 'relative', overflow: 'hidden' }}>
            {!currentProjectId ? (
              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', backgroundColor: '#1a1a1a' }}>
                <h2 style={{ color: '#fff', marginBottom: '10px' }}>Нет активных проектов</h2>
                <p style={{ color: '#888', marginBottom: '20px' }}>Создайте свой первый проект, чтобы начать планирование.</p>
                <button onClick={handleAddProject} style={{ padding: '12px 24px', background: '#4CAF50', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontSize: '16px', fontWeight: 'bold' }}>
                  + Создать проект
                </button>
              </div>
            ) : selectedTaskId ? (
              <TaskDetailsTable 
                task={selectedTask} 
                onClose={() => setSelectedTask(null)} 
                onEdit={handleEditClick} 
                onDelete={deleteTask} 
          />
  ) : (
    ganttTasks.length > 0 ? (
      <Gantt 
        tasks={ganttTasks} 
        viewMode={viewMode} 
        locale="rus"
        listCellWidth="0px"
        timeStep={60} 
        columnWidth={viewMode === ViewMode.Hour ? 60 : 100}
        onDateChange={handleTaskChange}
        onSelect={(task) => {
          console.log("Выбрана задача на графике:", task.name);
        }}
        onClick={() => setSelectedTask(null)} 
        barFill={80}
        fontSize="14px" 
        fontFamily="'Roboto', 'Helvetica', 'Arial', sans-serif"
        headerHeight={60}
        checkIsHoliday={(date) => {
          const isWeekend = date.getDay() === 0 || date.getDay() === 6;
          const isException = calendarExceptions.includes(date.toDateString());
          return isWeekend || isException; 
  }}
      />
    ) : (
      <div style={{ color: '#888', padding: '50px', textAlign: 'center' }}>Проект пуст</div>
    )
  )}
</main>

<aside 
    style={{ 
    width: '280px', minWidth: '280px', background: '#252525', borderLeft: '1px solid #333', padding: '15px', display: 'flex', flexDirection: 'column', gap: '15px', flexShrink: 0 }}>
  <h4 style={{ color: '#888', marginBottom: '15px', fontSize: '12px', textTransform: 'uppercase',letterSpacing: '1px',fontWeight: '600',fontFamily: 'sans-serif'
    }}>
      Рабочий календарь
    </h4>
  <div className="calendar-container">
    <Calendar 
  locale="ru-RU"
  value={null} 
  onChange={(date) => {
    toggleException(date); 
  }} 
  tileClassName={({ date }) => {
    const isException = calendarExceptions.includes(date.toDateString());
    return isException ? 'exception-tile' : null;
  }}
/>

  </div>
  
    <div style={{ background: '#1a1a1a', padding: '12px', borderRadius: '8px', border: '1px solid #333' }}>
     <h4 style={{ color: '#888', fontSize: '10px', textTransform: 'uppercase', marginTop: 0 }}>
      Рабочие часы проекта
     </h4>
     {currentProjectId && (
     <div style={{ color: '#4CAF50', fontWeight: 'bold', fontSize: '13px' }}>
        {(() => {
          const currentProject = projects.find(p => p.id === currentProjectId);
          const start = currentProject?.settings?.workingHours?.start || '09:00';
          const end = currentProject?.settings?.workingHours?.end || '18:00';
          return `${start} — ${end}`;
        })()}
     </div>
     )}


     <div style={{ fontSize: '10px', color: '#666', marginTop: '5px' }}>
        Дни: {(() => {
          const currentProject = projects.find(p => p.id === currentProjectId);
          const days = currentProject?.settings?.workDays || [1, 2, 3, 4, 5];
          const daysMap = {1:'Пн', 2:'Вт', 3:'Ср', 4:'Чт', 5:'Пт', 6:'Сб', 0:'Вс'};
          return days.map(d => daysMap[d]).join(', ');
        })()}
     </div>
  </div>

</aside>

        </div>
      </div>
            <ProjectModal 
              isOpen={isProjectModalOpen} 
              onClose={() => setIsProjectModalOpen(false)} 
              onSave={handleSaveProject} 
            />

      <TaskModal 
        isOpen={isModalOpen} 
        onClose={() => {
          setIsModalOpen(false);
          setEditingTask(null); 
        }} 
        onSave={handleSaveTask} 
        availableTasks={currentProjectTasks}
        initialData={editingTask} 
      />
    </div>
    
  );
}

// доп стили
const projectCircleStyle = { 
  width: '45px', height: '45px', borderRadius: '12px', color: '#fff', 
  display: 'flex', justifyContent: 'center', alignItems: 'center', 
  cursor: 'pointer', fontSize: '14px', border: '2px solid transparent', transition: '0.2s' 
};
const selectStyle = { background: '#333', color: '#fff', border: '1px solid #444', padding: '5px' };
const addButtonStyle = { padding: '8px 16px', background: '#4CAF50', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontWeight: 'bold' };

export default App;