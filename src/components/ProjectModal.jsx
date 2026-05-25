  import React, { useState, useEffect } from 'react'; 

  export const ProjectModal = ({ isOpen, onClose, onSave, project }) => {
    const [name, setName] = useState('');
    const [startTime, setStartTime] = useState('09:00');
    const [endTime, setEndTime] = useState('18:00');
    const [workDays, setWorkDays] = useState([1, 2, 3, 4, 5]);
  
    useEffect(() => {
    if (project) {
      setName(project.name || '');
      setStartTime(project.settings?.workingHours?.start || '09:00');
      setEndTime(project.settings?.workingHours?.end || '18:00');
      setWorkDays(project.settings?.workDays || [1, 2, 3, 4, 5]);
    } else {
      // Сброс при открытии окна создания
      setName('');
      setStartTime('09:00');
      setEndTime('18:00');
      setWorkDays([1, 2, 3, 4, 5]);
    }
}, [project, isOpen]);

  if (!isOpen) return null;

  const days = [
    { id: 1, label: 'Пн' }, { id: 2, label: 'Вт' }, { id: 3, label: 'Ср' },
    { id: 4, label: 'Чт' }, { id: 5, label: 'Пт' }, { id: 6, label: 'Сб' }, { id: 0, label: 'Вс' }
  ];

  const toggleDay = (id) => {
    setWorkDays(prev => prev.includes(id) ? prev.filter(d => d !== id) : [...prev, id]);
  };

  return (
    <div style={overlayStyle}>
      <div style={modalStyle}>
        <h3 style={{ marginTop: 0 }}>
          {project ? 'Редактировать проект' : 'Новый проект'}
        </h3>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
          <label style={labelStyle}>Название проекта
            <input style={inputStyle} value={name} onChange={e => setName(e.target.value)} placeholder="Введите название..." />
          </label>
          
          <div style={{ display: 'flex', gap: '10px' }}>
            <label style={labelStyle}>Начало дня
              <input type="time" style={inputStyle} value={startTime} onChange={e => setStartTime(e.target.value)} />
            </label>
            <label style={labelStyle}>Конец дня
              <input type="time" style={inputStyle} value={endTime} onChange={e => setEndTime(e.target.value)} />
            </label>
          </div>

          <label style={labelStyle}>Рабочие дни</label>
          <div style={{ display: 'flex', gap: '5px' }}>
            {days.map(day => (
              <button 
                key={day.id}
                onClick={() => toggleDay(day.id)}
                style={{
                  ...dayBtnStyle,
                  background: workDays.includes(day.id) ? '#4CAF50' : '#333'
                }}
              >
                {day.label}
              </button>
            ))}
          </div>

          <div style={{ display: 'flex', gap: '10px', marginTop: '10px' }}>
           <button 
            onClick={() => { 
              onSave({ 
                name: name, 
                settings: {
                  workingHours: { start: startTime, end: endTime },
                  workDays: workDays
                }
              });
              onClose(); 
            }} 
            style={saveBtnStyle}
          >
            {project ? 'Сохранить изменения' : 'Создать проект'}
          </button>
            <button onClick={onClose} style={cancelBtnStyle}>Отмена</button>
          </div>
        </div>
      </div>
    </div>
  );
};


const overlayStyle = { position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.8)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 2000 };
const modalStyle = { background: '#252525', padding: '25px', borderRadius: '8px', width: '350px', color: '#fff' };
const labelStyle = { display: 'flex', flexDirection: 'column', gap: '5px', fontSize: '12px', color: '#888' };
const inputStyle = { padding: '10px', background: '#1a1a1a', border: '1px solid #333', color: '#fff', borderRadius: '4px' };
const dayBtnStyle = { flex: 1, padding: '5px', border: 'none', borderRadius: '4px', color: '#fff', cursor: 'pointer', fontSize: '10px' };
const saveBtnStyle = { flex: 1, padding: '12px', background: '#4CAF50', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontWeight: 'bold' };
const cancelBtnStyle = { padding: '12px', background: '#444', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer' };
