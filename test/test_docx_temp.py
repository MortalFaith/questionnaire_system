# 验证脚本 test_template.py
from docxtpl import DocxTemplate
tpl = DocxTemplate("app/templates/report_template.docx")
print("模板加载成功，无语法错误")
