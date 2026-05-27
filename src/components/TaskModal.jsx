import React, { useState } from 'react';

export const TaskModal = ({ isOpen, onClose, onSave, availableTasks = [], initialData = null }) => {
  const [name, setName] = useState('');
  const [duration, setDuration] = useState(8);
  const [dependencies, setDependencies] = useState([]);
  const [color, setColor] = useState('#1976d2');

  React.useEffect(() => {
    if (isOpen && initialData) {
      setName(initialData.name || '');
      setDuration(initialData.duration_hours || 8);
      setColor(initialData.color || '#1976d2');
      setDependencies(initialData.dependencies || []);
    } else if (isOpen) {
      setName('');
      setDuration(8);
      setDependencies([]);
      setColor('#1976d2');
    }
  }, [isOpen, initialData]);

  if (!isOpen) return null;

  const addDependency = () => {
    setDependencies([...dependencies, { targetId: '', type: 'FS' }]);
  };

  const removeDependency = (index) => {
    setDependencies(dependencies.filter((_, i) => i !== index));
  };

  const updateDependency = (index, field, value) => {
    setDependencies(dependencies.map((d, i) => i === index ? { ...d, [field]: value } : d));
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    onSave({
      name,
      duration_hours: Number(duration),
      color,
      dependencies: dependencies.filter(d => d.targetId !== '')
    });
    onClose();
  };

  return (
    <div style={overlayStyle}>
      <div style={modalStyle}>
        <h3 style={{ marginTop: 0 }}>
          {initialData ? '✏️ Редактирование' : '➕ Новая задача'}
        </h3>
        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>

          <label style={labelStyle}>Название
            <input required style={inputStyle} value={name} onChange={e => setName(e.target.value)} />
          </label>

          <label style={labelStyle}>Длительность (часов)
            <input required type="number" style={inputStyle} value={duration} onChange={e => setDuration(e.target.value)} />
          </label>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <span style={{ fontSize: '12px', color: '#aaa' }}>Зависит от задач:</span>

            {dependencies.map((dep, index) => (
              <div key={index} style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                <select
                  style={{ ...inputStyle, flex: 1 }}
                  value={dep.targetId}
                  onChange={e => updateDependency(index, 'targetId', e.target.value)}
                >
                  <option value="">Выбрать задачу</option>
                  {availableTasks
                    .filter(t => t.id !== initialData?.id)
                    .map(t => <option key={t.id} value={t.id}>{t.name}</option>)
                  }
                </select>

                <select
                  style={{ ...inputStyle, width: '70px', padding: '8px 4px' }}
                  value={dep.type}
                  onChange={e => updateDependency(index, 'type', e.target.value)}
                >
                  <option value="FS">FS</option>
                  <option value="SS">SS</option>
                  <option value="FF">FF</option>
                  <option value="SF">SF</option>
                </select>

                <button
                  type="button"
                  onClick={() => removeDependency(index)}
                  style={{ background: '#f44336', color: '#fff', border: 'none', borderRadius: '4px', padding: '6px 10px', cursor: 'pointer' }}
                >
                  ✕
                </button>
              </div>
            ))}

            <button
              type="button"
              onClick={addDependency}
              style={{ background: '#333', color: '#aaa', border: '1px dashed #555', borderRadius: '4px', padding: '6px', cursor: 'pointer', fontSize: '12px' }}
            >
              + Добавить зависимость
            </button>
          </div>

          <label style={labelStyle}>Цвет категории
            <input type="color" style={{ ...inputStyle, height: '35px', padding: '2px' }} value={color} onChange={e => setColor(e.target.value)} />
          </label>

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
const modalStyle = { background: '#252525', padding: '25px', borderRadius: '8px', width: '380px', color: '#fff', maxHeight: '80vh', overflowY: 'auto' };
const labelStyle = { display: 'flex', flexDirection: 'column', gap: '5px', fontSize: '12px', color: '#aaa' };
const inputStyle = { padding: '8px', background: '#333', border: '1px solid #444', color: '#fff', borderRadius: '4px' };
const saveBtnStyle = { flex: 1, padding: '10px', background: '#4CAF50', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontWeight: 'bold' };
const cancelBtnStyle = { padding: '10px', background: '#444', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer' };