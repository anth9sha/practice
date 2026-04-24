from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Строка подключения (замените на свои данные)
# Формат: postgresql://пользователь:пароль@хост:порт/имя_базы
DATABASE_URL = "postgresql://postgres:1@localhost:5432/gantt_editor"

# Создаем движок
engine = create_engine(DATABASE_URL, echo=False) # echo=True выводит SQL-запросы в консоль

# Фабрика сессий
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()