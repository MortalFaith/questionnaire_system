# 在原有代码基础上追加
from fastapi import APIRouter, HTTPException, Response, Depends
from sqlalchemy.orm import Session
from app.models.schema import QuestionnaireData
from fastapi.responses import FileResponse
from app.models.db import SessionLocal, Submission, DocNumberSequence
from app.core.doc_generator import generate_word_document
import os
import uuid
import json
from pathlib import Path
from urllib.parse import quote
from datetime import datetime

router = APIRouter()

# 依赖项：获取数据库会话
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# [修改] 修改 submit 接口，存入数据库
@router.post("/submit")
async def submit_questionnaire(data: QuestionnaireData, db: Session = Depends(get_db)):
    try:
        task_id = str(uuid.uuid4())[:8]
        data.task_id = task_id
        
        # 生成初始文档 (无正式编号)
        file_path = generate_word_document(data, doc_number=None)
        
        # 存入数据库
        db_record = Submission(
            task_id=task_id,
            client_name=data.client_name,
            form_data=json.dumps(data.dict()),
            is_declared=False,
            file_path=file_path
        )
        db.add(db_record)
        db.commit()
        db.refresh(db_record)
        
        return {
            "status": "success",
            "task_id": task_id,
            "message": "文档生成成功",
            "filename": Path(file_path).name
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

# [新增] 获取列表接口
@router.get("/list")
async def list_submissions(db: Session = Depends(get_db)):
    records = db.query(Submission).order_by(Submission.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "task_id": r.task_id,
            "client_name": r.client_name,
            "doc_number": r.doc_number,
            "is_declared": r.is_declared,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M")
        }
        for r in records
    ]

# [修改] 替换原有的 download_document 接口
@router.get("/download/{task_id}")
async def download_document(task_id: str, db: Session = Depends(get_db)):
    record = db.query(Submission).filter(Submission.task_id == task_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    
    # [修改] 从序列获取当前编号，而不是从记录中读取
    current_year = datetime.now().year
    seq_record = db.query(DocNumberSequence).filter_by(current_year=current_year).first()
    
    if seq_record:
        # 当前编号 = 已使用的序号 + 1（即下一份将使用的编号）
        current_number = f"{current_year}-{str(seq_record.current_seq + 1).zfill(3)}"
    else:
        current_number = f"{current_year}-001"
    
    print(f"[DEBUG] 下载文档，当前编号 = {current_number}")
    
    data_dict = json.loads(record.form_data)
    data_obj = QuestionnaireData(**data_dict)
    file_path = Path(generate_word_document(data_obj, doc_number=current_number))
    
    safe_filename = quote(file_path.name)
    return FileResponse(
        path=str(file_path),
        media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        filename=file_path.name,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{safe_filename}"}
    )


# [修改] 替换原有的 mark_declared 接口
@router.post("/declare/{record_id}")
async def mark_declared(record_id: int, db: Session = Depends(get_db)):
    record = db.query(Submission).filter(Submission.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    
    if record.is_declared:
        return {"status": "info", "message": "已申报"}

    # 获取或创建当前年份的序列
    current_year = datetime.now().year
    seq_record = db.query(DocNumberSequence).filter_by(current_year=current_year).first()
    
    if not seq_record:
        seq_record = DocNumberSequence(current_year=current_year, current_seq=0)
        db.add(seq_record)
        db.commit()
        db.refresh(seq_record)
    
    # 序号 +1（表示这份文档已使用了一个编号）
    seq_record.current_seq += 1
    used_number = f"{current_year}-{str(seq_record.current_seq).zfill(3)}"
    
    # [修改] 只更新申报状态，不再设置 doc_number
    record.is_declared = True
    
    db.commit()
    
    return {"status": "success", "doc_number": used_number, "message": f"已申报，使用编号 {used_number}"}


# [新增] 手动设置编号接口
@router.post("/set-number")
async def set_doc_number(year: int, seq: int, db: Session = Depends(get_db)):
    """手动设置指定年份的编号序列"""
    seq_record = db.query(DocNumberSequence).filter_by(current_year=year).first()
    
    if seq_record:
        seq_record.current_seq = seq
        seq_record.updated_at = datetime.now()
    else:
        seq_record = DocNumberSequence(current_year=year, current_seq=seq)
        db.add(seq_record)
    
    db.commit()
    
    return {
        "status": "success", 
        "message": f"编号序列已更新：{year}-{str(seq).zfill(3)}",
        "year": year,
        "seq": seq
    }

# [修改] 替换原有的 /number-sequence 接口
@router.get("/number-sequence")
async def get_number_sequence(db: Session = Depends(get_db)):
    """获取当前年份的编号序列"""
    current_year = datetime.now().year
    seq_record = db.query(DocNumberSequence).filter_by(current_year=current_year).first()
    
    if not seq_record:
        return {
            "year": current_year,
            "seq": 0,
            "current_number": f"{current_year}-000",
            "updated_at": None
        }
    
    return {
        "year": seq_record.current_year,
        "seq": seq_record.current_seq,
        "current_number": f"{seq_record.current_year}-{str(seq_record.current_seq).zfill(3)}",
        "updated_at": seq_record.updated_at.strftime("%Y-%m-%d %H:%M") if seq_record.updated_at else None
    }
