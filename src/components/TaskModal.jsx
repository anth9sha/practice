import React, { useState } from 'react';


export const TaskModal = ({ isOpen, onClose, onSave, availableTasks = [], initialData = null }) => {
  const [name, setName] = useState('');
  const [duration, setDuration] = useState(8);
  const [dependency, setDependency] = useState('');
  const [depType, setDepType] = useState('FS'); 
  const [color, setColor] = useState('#1976d2');
  const [showColorPicker, setShowColorPicker] = useState(false);

 
  React.useEffect(() => {
    if (isOpen && initialData) {
      setName(initialData.name || '');
      setDuration(initialData.duration_hours || 8);
      setColor(initialData.color || '#1976d2');
      const firstDep = initialData.dependencies && initialData.dependencies[0];
      setDependency(firstDep ? firstDep.targetId : '');
      setDepType(firstDep ? firstDep.type : 'FS');
    } else if (isOpen) {
      setName(''); 
      setDuration(8); 
      setDependency(''); 
      setDepType('FS');
      setColor('#1976d2');
    }
  }, [isOpen, initialData]);

  if (!isOpen) return null;

  const handleSubmit = (e) => {
    e.preventDefault();
    onSave({
      name,
      duration_hours: Number(duration),
      dependencies: dependency ? [{ targetId: dependency, type: depType }] : [],
      color
    });
    onClose();
  };

  return (
    <div style={overlayStyle}>
      <div style={modalStyle}>
        <h3 style={{ marginTop: 0 }}>
          {initialData ? ' Редактирование' : '➕ Новая задача'}
        </h3>
        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          
          <label style={labelStyle}>Название
            <input required style={inputStyle} value={name} onChange={e => setName(e.target.value)} />
          </label>

          <label style={labelStyle}>Длительность (часов)
            <input required type="number" style={inputStyle} value={duration} onChange={e => setDuration(e.target.value)} />
          </label>

          <label style={labelStyle}>Зависит от задачи:
            <select style={inputStyle} value={dependency} onChange={e => setDependency(e.target.value)}>
              <option value="">Нет зависимости</option>
              {availableTasks
                .filter(t => t.id !== initialData?.id) // Нельзя зависеть от самого себя
                .map(t => (
                  <option key={t.id} value={t.id}>{t.name}</option>
                ))
              }
            </select>
          </label>

          {dependency && (
            <label style={labelStyle}>Тип связи:
              <select style={inputStyle} value={depType} onChange={e => setDepType(e.target.value)}>
                <option value="FS">FS (Конец-Начало)</option>
                <option value="SS">SS (Начало-Начало)</option>
                <option value="FF">FF (Конец-Конец)</option>
                <option value="SF">SF (Начало-Конец)</option>
              </select>
            </label>
          )}

           <label style={labelStyle}>Цвет категории</label>
          {!showColorPicker ? (
            <div 
              onClick={() => setShowColorPicker(true)} 
              style={{ width: '100%', height: '35px', background: color, borderRadius: '4px', cursor: 'pointer', border: '1px solid #444' }}
              title="Нажмите, чтобы изменить цвет"
            />
          ) : (
            <div style={{ display: 'flex', gap: '10px' }}>
              <input 
                type="color" 
                style={{ ...inputStyle, height: '35px', padding: '2px', flex: 1, cursor: 'pointer' }} 
                value={color} 
                onChange={e => setColor(e.target.value)} 
              />
              <button 
                type="button" 
                onClick={() => setShowColorPicker(false)} 
                style={{ padding: '0 15px', background: '#607d8b', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer' }}
              >
                ОК
              </button>
            </div>
          )}

          <div style={{ display: 'flex', gap: '10px', marginTop: '10px' }}>
            <button type="submit" style={saveBtnStyle}>
                {initialData ? 'Сохранить' : 'Создать'}
            </button>
            <button type="button" onClick={onClose} style={cancelBtnStyle}>Отмена</button>
          </div>
        </form>
      </div>
    </div>
  );
};

const overlayStyle = { position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.8)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 };
const modalStyle = { background: '#252525', padding: '25px', borderRadius: '8px', width: '350px', color: '#fff' };
const labelStyle = { display: 'flex', flexDirection: 'column', gap: '5px', fontSize: '12px', color: '#aaa' };
const inputStyle = { padding: '8px', background: '#333', border: '1px solid #444', color: '#fff', borderRadius: '4px' };
const saveBtnStyle = { flex: 1, padding: '10px', background: '#4CAF50', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontWeight: 'bold' };
const cancelBtnStyle = { padding: '10px', background: '#444', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer' };
