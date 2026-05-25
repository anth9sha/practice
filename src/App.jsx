import React from 'react';
import { Gantt, ViewMode } from 'gantt-task-react';
import "gantt-task-react/dist/index.css";
import { useGanttStore } from './store/useGanttStore';
import { TaskModal } from './components/TaskModal';
import Calendar from 'react-calendar'; 
import 'react-calendar/dist/Calendar.css';
import './Calendar.css'; 
import { ProjectModal } from './components/ProjectModal';

const API_URL = 'http://localhost:8000';

const formatDate = (isoString) => {
  if (!isoString) return 'Не рассчитано'
  return new Date(isoString).toLocaleString('ru-RU', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Europe/Moscow' 
  })
}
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
      <div style={detailBoxStyle}><strong>Ранний старт (ES):</strong> {formatDate(task.early_start) || 'Не рассчитано'}</div>
      <div style={detailBoxStyle}><strong>Ранний финиш (EF):</strong> {formatDate(task.early_finish) || 'Не рассчитано'}</div>
      <div style={detailBoxStyle}><strong>Поздний старт (LS):</strong> {formatDate(task.late_start) || 'Не рассчитано'}</div>
      <div style={detailBoxStyle}><strong>Поздний финиш (LF):</strong> {formatDate(task.late_finish) || 'Не рассчитано'}</div>
      <div style={detailBoxStyle}><strong>Резерв времени:</strong> {task.total_float || 0} ч.</div>
      <div style={detailBoxStyle}>
        <strong>Критичность:</strong> {task.is_critical ? <span style={{color: '#ff4d4f'}}> КРИТИЧЕСКАЯ</span> : ' В норме'}
      </div>
    </div>

    {/* НОВАЯ КНОПКА РЕДАКТИРОВАНИЯ */}
    <div style={{ marginTop: '30px' }}>
      <button 
        onClick={() => onEdit(task)} // Вызываем переданную функцию
        style={{ 
          padding: '12px 24px', 
          background: '#1976d2', 
          color: '#fff', 
          border: 'none', 
          borderRadius: '4px', 
          cursor: 'pointer', 
          fontWeight: 'bold',
          fontSize: '14px' 
        }}
      >
       Редактировать задачу
      </button>
      <button
        onClick={()=> onDelete(task.id)}
        style={{ 
          padding: '12px 24px', 
          background: '#f44336', 
          color: '#fff', 
          border: 'none', 
          borderRadius: '4px', 
          cursor: 'pointer', 
          fontWeight: 'bold',
          fontSize: '14px' 
        }}
        > Удалить задачу 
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
        undoStack, redoStack, undo, redo,
        fetchProjects, moveTaskStart,
        optimizeProjectSchedule,
        recommendations
      } = useGanttStore();
        
    React.useEffect(() => {
      fetchProjects();
    }, []);
  const [isModalOpen, setIsModalOpen] = React.useState(false);
  const [editingTask, setEditingTask] = React.useState(null);
  const [isProjectModalOpen, setIsProjectModalOpen] = React.useState(false);
  const [isEditMode, setIsEditMode] = React.useState(false);
  const [showCriticalOnly, setShowCriticalOnly] = React.useState(false);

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
    setIsEditMode(false);
    setIsProjectModalOpen(true); 
  };

  const handleSaveProject = async (projectData) => {
    try {
      const response = await fetch(`${API_URL}/projects`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(projectData) // Отправляем projectData напрямую
      });
      
      if (response.ok) {
        window.location.reload(); 
      } else {
        alert("Ошибка при создании проекта");
      }
    } catch (e) {
      alert("Сетевая ошибка");
    }
  };

 const handleDeleteProject = async (projectId) => {
    if (!projectId) return;
    
    // Используем API_URL
    if (window.confirm("Вы уверены, что хотите удалить проект?")) {
      try {
        const response = await fetch(`${API_URL}/projects/${projectId}`, { method: 'DELETE' });
        
        if (response.ok) {
          window.location.reload(); 
        } else {
          const errorText = await response.text();
          alert(`Ошибка удаления: ${errorText}`);
        }
      } catch (e) {
        alert(`Сетевая ошибка: ${e.message}`);
      }
    }
};

const handleUpdateProject = async (projectId, projectData) => {
    console.log("DEBUG: Отправляю на сервер:", JSON.stringify(projectData));

    try {
      // ВАЖНО: Добавлено /settings в конец URL
      const response = await fetch(`${API_URL}/projects/${projectId}/settings`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(projectData) 
      });
      
      const result = await response.text();
      
      if (response.ok) {
        window.location.reload(); 
      } else {
        alert(`Ошибка сервера (${response.status}): ${result}`);
      }
    } catch (e) {
      console.error("DEBUG: Сетевая ошибка:", e);
      alert("Сетевая ошибка. Проверьте консоль F12.");
    }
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

const ganttTasks = currentProjectTasks
  .filter(t => t.early_start && t.early_finish) // только рассчитанные
  .sort((a, b) => {
    // Сортируем: превращаем даты в миллисекунды и сравниваем
    return new Date(a.early_start) - new Date(b.early_start);
  })
  .map(t => {
    const startDate = new Date(t.early_start)
    const endDate = new Date(t.early_finish)
    const taskColor = t.is_critical ? '#f44336' : (t.color || '#1976d2')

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
    <div style={{ 
      display: 'flex', 
      height: '100vh', 
      width: '100vw', 
      backgroundColor: '#1a1a1a', 
      color: '#fff', 
      overflow: 'hidden',
      position: 'absolute', 
      top: 0,
      left: 0,
      margin: 0,
      padding: 0
    }}>
      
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
        
        {/* шапка */}
        <header style={{ padding: '15px 25px', borderBottom: '1px solid #333', display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: '#252525' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
            <h1 style={{ margin: 0, fontSize: '18px' }}>
              {projects.find(p => p.id === currentProjectId)?.name || 'Gantt Editor'}
            </h1>

              {/* КНОПКИ УПРАВЛЕНИЯ ПРОЕКТОМ */}
              {currentProjectId && (
                <div style={{ display: 'flex', gap: '8px' }}>
                  <button 
                  onClick={() => { setIsEditMode(true); setIsProjectModalOpen(true); }} 
                  style={{...addButtonStyle, background: '#607d8b'}}>
                    Редактировать
                  </button>
                  <button onClick={() => handleDeleteProject(currentProjectId)} style={{...addButtonStyle, background: '#f44336'}}>
                    Удалить
                  </button>
                </div>
              )}

              <select value={viewMode} onChange={(e) => setViewMode(e.target.value)} style={selectStyle}>
                <option value={ViewMode.Hour}>Часы</option>
                <option value={ViewMode.Day}>Дни</option>
                <option value={ViewMode.Week}>Неделя</option>
              </select>
          </div>
          
          {currentProjectId && (
            <div style={{ display: 'flex', gap: '10px' }}>
              
              
              <button
                onClick={() => optimizeProjectSchedule(currentProjectId)}
                style={{
                  ...addButtonStyle,
                  background: '#1976d2',
                }}
                title="Сбросить ручные сдвиги и сжать расписание до минимума"
              >
                Оптимизировать сроки
              </button>

              <button 
                onClick={undo}
                disabled={undoStack.length === 0}
                style={{ 
                  ...addButtonStyle, 
                  background: undoStack.length === 0 ? '#444' : '#607d8b',
                  cursor: undoStack.length === 0 ? 'not-allowed' : 'pointer',
                  opacity: undoStack.length === 0 ? 0.6 : 1
                }}
                title="Отменить последнее действие (Ctrl+Z)"
              >
                ↩ Отменить
              </button>

              <button
                onClick={redo}
                disabled={redoStack.length === 0}
                style={{
                  ...addButtonStyle,
                  background: redoStack.length === 0 ? '#444' : '#607d8b',
                  cursor: redoStack.length === 0 ? 'not-allowed' : 'pointer',
                  opacity: redoStack.length === 0 ? 0.6 : 1
                }}
                title="Восстановить"
              >
                ↪ Восстановить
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
                onDelete={(id) => {
                  setSelectedTask(null); 
                  deleteTask(id);        
  }}
              />
) : (
    ganttTasks.length > 0 ? (
      <div 
        style={{ 
          height: 'calc(100vh - 67px)', 
          width: '100%',
          overflow: 'auto',             
          background: '#1d1d1d', 
          borderRadius: '8px',
          border: '1px solid #333'
        }}
      >
        <Gantt 
          tasks={ganttTasks} 
          viewMode={viewMode} 
          locale="rus"
          
          listCellWidth=""               
          TaskListHeader={() => null}   
          TaskListTable={() => null}    
          
          timeStep={60} 
          columnWidth={viewMode === ViewMode.Hour ? 60 : 100}
          onDateChange={handleTaskChange}
          onSelect={(task) => console.log("Выбрана задача:", task.name)}
          onClick={() => setSelectedTask(null)} 
          barFill={80}
          fontSize="14px" 
          fontFamily="'Roboto', 'Helvetica', 'Arial', sans-serif"
          headerHeight={60}
          rowHeight={45}
        />
      </div>
    ) : (
      <div style={{ color: '#888', padding: '50px', textAlign: 'center' }}>Проект пуст</div>
    )
  )}

</main>
<aside style={{ 
    width: '280px', minWidth: '280px', background: '#252525', borderLeft: '1px solid #333', padding: '15px', display: 'flex', flexDirection: 'column', gap: '15px', flexShrink: 0 
}}>
  <h4 style={{ 
      color: '#888', marginBottom: '15px', fontSize: '12px', textTransform: 'uppercase', letterSpacing: '1px', fontWeight: '600', fontFamily: 'sans-serif'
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
    {currentProjectId &&(
    <div style={{ background: '#1a1a1a', padding: '12px', borderRadius: '8px', border: '1px solid #333' }}>
     <h4 style={{ color: '#888', fontSize: '10px', textTransform: 'uppercase', marginTop: 0 }}>
      Рабочие часы проекта
     </h4>
     
     <div style={{ color: '#4CAF50', fontWeight: 'bold', fontSize: '13px' }}>
        {(() => {
          const currentProject = projects.find(p => p.id === currentProjectId);
          const start = currentProject?.settings?.workingHours?.start || '09:00';
          const end = currentProject?.settings?.workingHours?.end || '18:00';
          return `${start} — ${end}`;
        })()}
     </div>
     


     <div style={{ fontSize: '10px', color: '#666', marginTop: '5px' }}>
        Дни: {(() => {
          const currentProject = projects.find(p => p.id === currentProjectId);
          const days = currentProject?.settings?.workDays || [1, 2, 3, 4, 5];
          const daysMap = {1:'Пн', 2:'Вт', 3:'Ср', 4:'Чт', 5:'Пт', 6:'Сб', 0:'Вс'};
          return days.map(d => daysMap[d]).join(', ');
        })()}
     </div>
  </div>
 )}
  {/* блок рекомендаций */}
    <div style={{ marginTop: '25px', paddingTop: '20px', borderTop: '1px solid #444' }}>
      <h3 style={{ margin: '0 0 15px 0', fontSize: '15px', color: '#fff', display: 'flex', alignItems: 'center', gap: '8px' }}>
         Рекомендательная система
      </h3>
      
      {(!recommendations || recommendations.length === 0) ? (
        <p style={{ color: '#888', fontSize: '13px', margin: 0, fontStyle: 'italic' }}>
          Анализ графа завершен. Избыточных связей и критических узких мест не обнаружено.
        </p>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', maxHeight: '350px', overflowY: 'auto', paddingRight: '5px' }}>
          {recommendations.map((rec, idx) => {
            const cardStyles = {
              danger: { bg: 'rgba(244, 67, 54, 0.15)', border: '#f44336' },
              warning: { bg: 'rgba(255, 152, 0, 0.15)', border: '#ff9800' },
              success: { bg: 'rgba(76, 175, 80, 0.15)', border: '#4caf50' },
              info: { bg: 'rgba(33, 150, 243, 0.15)', border: '#2196f3' }
            }[rec.type] || { bg: '#333', border: '#555' };

            return (
              <div 
                key={idx} 
                style={{ 
                  padding: '10px 12px', 
                  background: cardStyles.bg, 
                  borderLeft: `4px solid ${cardStyles.border}`, 
                  borderRadius: '4px',
                  fontSize: '12px',
                  color: '#e0e0e0',
                  lineHeight: '1.4'
                }}
              >
                {rec.text}
              </div>
            );
          })}
        </div>
      )}
    </div>    
   
</aside>

        </div>
      </div>
            <ProjectModal 
              isOpen={isProjectModalOpen} 
              onClose={() => setIsProjectModalOpen(false)} 
              onSave={(data) => {
                if (isEditMode && currentProjectId) {
                  handleUpdateProject(currentProjectId, data);
                } else {
                  handleSaveProject(data);
                }
                setIsProjectModalOpen(false);
              }}
              project={isEditMode ? projects.find(p => p.id === currentProjectId) : null} 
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