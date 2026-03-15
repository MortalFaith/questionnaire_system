from docxtpl import DocxTemplate
from pathlib import Path
import os
from app.models.schema import QuestionnaireData

TEMPLATE_PATH = Path("app/templates/report_template.docx")
OUTPUT_DIR = Path("app/outputs")

def generate_word_document(data: QuestionnaireData, doc_number: str = None) -> str:
    """生成 Word 文档并返回文件路径"""
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    tpl = DocxTemplate(TEMPLATE_PATH)
    
    # [修改] 兼容 Pydantic V2
    try:
        context = data.model_dump()  # Pydantic V2 使用 model_dump
    except AttributeError:
        context = data.dict()        # Pydantic V1 使用 dict

    context['doc_number'] = doc_number if doc_number else "NONE"

    # 2. [新增] 处理包装件选项的勾选逻辑
    # 定义所有选项的 value (需与 H5 表单中的 value 一致)
    all_options = {
        "mark_single": "单一包件",
        "mark_20": "20集装箱",
        "mark_40": "40集装箱",
        "mark_other": "其它"
    }

    # 初始化所有标记为未选中 □
    selected_value = data.packaging_option or ""
    for key, value in all_options.items():
        if selected_value == value:
            context[key] = "\u2611" # 选中
        else:
            context[key] = "□"   # 未选中
        
    # 处理 None 值
    for key, value in context.items():
        if value is None:
            context[key] = ""
            
    tpl.render(context)
    
    # [修改] 文件名中使用当前编号或 task_id
    num_suffix = doc_number if doc_number else data.task_id
    filename = f"report_{data.client_name}_{num_suffix}.docx"
    save_path = OUTPUT_DIR / filename

    # [新增] 如果文件已存在，先删除（避免堆积）
    if save_path.exists():
        try:
            save_path.unlink()
        except:
            pass

    tpl.save(str(save_path))
    
    return str(save_path)
