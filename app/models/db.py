from sqlalchemy import Column, Integer, String, DateTime, Boolean, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

Base = declarative_base()

class Submission(Base):
    __tablename__ = "submissions"
    
    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(String, unique=True, index=True)
    client_name = Column(String)
    # 存储原始 JSON 数据以便重新生成
    form_data = Column(String) 
    doc_number = Column(String, nullable=True)  # 编号，如 2026-073
    is_declared = Column(Boolean, default=False)  # 是否已申报
    created_at = Column(DateTime, default=datetime.now)
    file_path = Column(String, nullable=True)

# 数据库初始化配置
SQLALCHEMY_DATABASE_URL = "sqlite:///./app.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)

# [修改] 在 app/models/db.py 中新增类

class DocNumberSequence(Base):
    __tablename__ = "doc_number_sequence"
    
    id = Column(Integer, primary_key=True, index=True)
    current_year = Column(Integer, unique=True)  # 年份，如 2026
    current_seq = Column(Integer, default=0)     # 当前序号，如 73
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

# [修改] 在 init_db 函数中确保新表被创建
def init_db():
    Base.metadata.create_all(bind=engine)
    
    # 初始化当前年份的序列（如果不存在）
    db = SessionLocal()
    try:
        current_year = datetime.now().year
        exists = db.query(DocNumberSequence).filter_by(current_year=current_year).first()
        if not exists:
            # 查询最后一条已申报记录，延续编号
            last_record = db.query(Submission).filter(
                Submission.is_declared == True,
                Submission.doc_number.like(f"{current_year}-%")
            ).order_by(Submission.created_at.desc()).first()
            
            if last_record and last_record.doc_number:
                try:
                    last_seq = int(last_record.doc_number.split("-")[1])
                    seq = DocNumberSequence(current_year=current_year, current_seq=last_seq)
                except:
                    seq = DocNumberSequence(current_year=current_year, current_seq=0)
            else:
                seq = DocNumberSequence(current_year=current_year, current_seq=0)
            db.add(seq)
            db.commit()
    finally:
        db.close()

