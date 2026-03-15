from pydantic import BaseModel, Field
from typing import Optional, List

class QuestionnaireData(BaseModel):
    client_name: str = Field(..., description="作业委托人")
    vessel_voyage: str = Field(..., description="船名/航次")
    pol_terminal: str = Field(..., description="起运港/码头")
    pod_terminal: str = Field(..., description="目的港/码头")
    cargo_name: str = Field(..., description="货物名称")
    cas_no: Optional[str] = Field(None, description="CAS 号")
    quantity: str = Field(..., description="作业量")
    packaging_option: str = Field(..., description="包装件")
    documents_container: str = Field(..., description="附交的相关单证及集装箱箱号")
    container_numbers: str = Field(..., description="箱号")
    
    # 系统自动生成字段
    task_id: Optional[str] = None
