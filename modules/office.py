# -*- coding: utf-8 -*-
"""
办公自动化模块
功能：Word、PPT、Excel、PDF处理、OCR识别、AI思维导图等
"""

import os
from typing import Dict, List, Optional
from pathlib import Path


class OfficeModule:
    """办公自动化模块"""
    
    def __init__(self, config: Dict):
        self.config = config.get('office', {})
        self.supported_formats = {
            'word': ['.doc', '.docx', '.wps'],
            'excel': ['.xls', '.xlsx', '.csv', '.et'],
            'ppt': ['.ppt', '.pptx', '.dps'],
            'pdf': ['.pdf']
        }
    
    def create_word_document(self, title: str, content: str, output_path: str) -> Dict:
        """创建Word文档"""
        try:
            from docx import Document
            from docx.shared import Pt
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            
            doc = Document()
            
            # 添加标题
            heading = doc.add_heading(title, 0)
            heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # 添加内容
            paragraphs = content.split('\n')
            for para in paragraphs:
                if para.strip():
                    doc.add_paragraph(para)
            
            # 保存文档
            doc.save(output_path)
            
            return {
                'success': True,
                'file_path': output_path,
                'message': 'Word文档创建成功'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def create_excel_sheet(self, data: List[List], output_path: str, sheet_name: str = 'Sheet1') -> Dict:
        """创建Excel表格"""
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, Alignment, PatternFill
            
            wb = Workbook()
            ws = wb.active
            ws.title = sheet_name
            
            # 设置表头样式
            header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
            header_font = Font(bold=True, color='FFFFFF')
            
            # 写入数据
            for row_idx, row_data in enumerate(data, 1):
                for col_idx, value in enumerate(row_data, 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)
                    
                    # 第一行设置为表头
                    if row_idx == 1:
                        cell.fill = header_fill
                        cell.font = header_font
                        cell.alignment = Alignment(horizontal='center')
                    
                    # 自动调整列宽
                    col_letter = ws.cell(row=1, column=col_idx).column_letter
                    max_length = 0
                    column = [str(cell.value) for cell in ws[col_letter]]
                    max_length = max(len(str(x)) for x in column)
                    adjusted_width = min(max_length + 2, 50)
                    ws.column_dimensions[col_letter].width = adjusted_width
            
            # 保存工作簿
            wb.save(output_path)
            
            return {
                'success': True,
                'file_path': output_path,
                'rows': len(data),
                'columns': len(data[0]) if data else 0,
                'message': 'Excel表格创建成功'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def create_chart_in_excel(self, excel_path: str, chart_type: str = 'line', data_range: str = 'A1:D10') -> Dict:
        """在Excel中创建图表"""
        try:
            from openpyxl import load_workbook
            from openpyxl.chart import LineChart, BarChart, PieChart, Reference
            from openpyxl.chart.series import DataPoint
            
            wb = load_workbook(excel_path)
            ws = wb.active
            
            chart = None
            if chart_type == 'line':
                chart = LineChart()
            elif chart_type == 'bar' or chart_type == 'column':
                chart = BarChart()
            elif chart_type == 'pie':
                chart = PieChart()
            else:
                chart = LineChart()
            
            # 解析数据范围
            parts = data_range.split(':')
            ref = Reference(ws, min_col=1, min_row=1, max_col=4, max_row=10)
            
            chart.add_data(ref)
            chart.title = '数据图表'
            
            # 将图表添加到工作表
            ws.add_chart(chart, 'E1')
            
            wb.save(excel_path)
            
            return {
                'success': True,
                'file_path': excel_path,
                'chart_type': chart_type,
                'message': '图表创建成功'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def create_ppt_presentation(self, title: str, slides_content: List[Dict], output_path: str) -> Dict:
        """创建PPT演示文稿"""
        try:
            from pptx import Presentation
            from pptx.util import Inches, Pt
            from pptx.enum.text import PP_ALIGN
            
            prs = Presentation()
            
            # 添加标题页
            slide_layout = prs.slide_layouts[0]
            slide = prs.slides.add_slide(slide_layout)
            title_shape = slide.shapes.title
            subtitle_shape = slide.placeholders[1]
            
            title_shape.text = title
            subtitle_shape.text = '由openclaw自动生成'
            
            # 添加内容页
            for slide_data in slides_content:
                slide_layout = prs.slide_layouts[1]
                slide = prs.slides.add_slide(slide_layout)
                
                # 设置标题
                title_shape = slide.shapes.title
                title_shape.text = slide_data.get('title', '')
                
                # 设置内容
                if 'content' in slide_data:
                    body_shape = slide.placeholders[1]
                    tf = body_shape.text_frame
                    tf.text = slide_data['content']
                
                # 如果有图片
                if 'image' in slide_data:
                    if os.path.exists(slide_data['image']):
                        slide.shapes.add_picture(
                            slide_data['image'],
                            Inches(1),
                            Inches(3),
                            width=Inches(8)
                        )
            
            # 保存演示文稿
            prs.save(output_path)
            
            return {
                'success': True,
                'file_path': output_path,
                'slides_count': len(slides_content) + 1,
                'message': 'PPT创建成功'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def convert_pdf_to_text(self, pdf_path: str) -> Dict:
        """PDF转文本"""
        try:
            import pdfplumber
            
            text_content = ''
            
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        text_content += text + '\n\n'
            
            return {
                'success': True,
                'text': text_content,
                'pages': len(pdf.pages),
                'message': 'PDF转换成功'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def convert_pdf_to_images(self, pdf_path: str, output_dir: str) -> Dict:
        """PDF转图片"""
        try:
            from pdf2image import convert_from_path
            
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)
            
            images = convert_from_path(pdf_path)
            
            saved_files = []
            for i, image in enumerate(images):
                output_path = os.path.join(output_dir, 'page_' + str(i+1) + '.png')
                image.save(output_path, 'PNG')
                saved_files.append(output_path)
            
            return {
                'success': True,
                'images_count': len(saved_files),
                'output_dir': output_dir,
                'files': saved_files,
                'message': 'PDF转图片成功'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def ocr_image(self, image_path: str, language: str = 'chi_sim+eng') -> Dict:
        """OCR识别图片文字"""
        try:
            import pytesseract
            from PIL import Image
            
            img = Image.open(image_path)
            text = pytesseract.image_to_string(img, lang=language)
            
            return {
                'success': True,
                'text': text,
                'image_path': image_path,
                'message': 'OCR识别成功'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def convert_format(self, input_path: str, output_format: str, output_path: str = None) -> Dict:
        """文件格式转换"""
        try:
            if not output_path:
                base_name = os.path.splitext(input_path)[0]
                output_path = base_name + '.' + output_format
            
            input_ext = os.path.splitext(input_path)[1].lower()
            output_ext = '.' + output_format.lower()
            
            # PDF转Word
            if input_ext == '.pdf' and output_ext in ['.docx', '.doc']:
                # 需要使用专门的库
                return {
                    'success': False,
                    'error': 'PDF转Word需要额外工具支持'
                }
            
            # Word转PDF
            elif input_ext in ['.docx', '.doc'] and output_ext == '.pdf':
                # 使用comtypes调用Word
                import comtypes.client
                word = comtypes.client.CreateObject('Word.Application')
                word.Visible = False
                
                doc = word.Documents.Open(os.path.abspath(input_path))
                doc.SaveAs(os.path.abspath(output_path), FileFormat=17)  # 17 = pdf
                doc.Close()
                word.Quit()
                
                return {
                    'success': True,
                    'file_path': output_path,
                    'message': '格式转换成功'
                }
            
            # Excel转CSV
            elif input_ext in ['.xlsx', '.xls'] and output_ext == '.csv':
                import pandas as pd
                df = pd.read_excel(input_path)
                df.to_csv(output_path, index=False, encoding='utf-8-sig')
                
                return {
                    'success': True,
                    'file_path': output_path,
                    'message': '格式转换成功'
                }
            
            else:
                return {
                    'success': False,
                    'error': '不支持的转换格式：' + input_ext + ' -> ' + output_ext
                }
        
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def generate_mind_map(self, topic: str, subtopics: List[str], output_path: str) -> Dict:
        """生成思维导图（简化版）"""
        try:
            from pptx import Presentation
            from pptx.util import Inches
            
            prs = Presentation()
            slide = prs.slides.add_slide(prs.slide_layouts[6])  # 空白页
            
            # 添加中心主题
            left = Inches(4)
            top = Inches(2)
            width = Inches(2)
            height = Inches(1)
            
            shape = slide.shapes.add_shape(
                1,  # msoShapeRectangle
                left, top, width, height
            )
            shape.text = topic
            shape.fill.solid()
            shape.fill.fore_color.rgb = None
            
            # 添加子主题
            for i, subtopic in enumerate(subtopics[:6]):  # 最多6个子主题
                angle = (i * 60) * 3.14159 / 180
                sub_left = Inches(4 + 2.5 * (angle % 3.14159))
                sub_top = Inches(2 + 1.5 * (angle // 3.14159))
                
                sub_shape = slide.shapes.add_shape(
                    1,
                    sub_left, sub_top, Inches(1.5), Inches(0.8)
                )
                sub_shape.text = subtopic
            
            prs.save(output_path)
            
            return {
                'success': True,
                'file_path': output_path,
                'message': '思维导图已导出为PPT格式'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def auto_beautify_ppt(self, ppt_path: str, template_style: str = 'professional') -> Dict:
        """自动美化PPT"""
        try:
            from pptx import Presentation
            from pptx.util import Inches, Pt
            from pptx.dml.color import RGBColor
            
            prs = Presentation(ppt_path)
            
            # 定义配色方案
            color_schemes = {
                'professional': {
                    'primary': RGBColor(68, 114, 196),
                    'secondary': RGBColor(255, 255, 255),
                    'accent': RGBColor(237, 125, 49)
                },
                'creative': {
                    'primary': RGBColor(112, 48, 160),
                    'secondary': RGBColor(255, 255, 255),
                    'accent': RGBColor(255, 192, 0)
                },
                'minimalist': {
                    'primary': RGBColor(0, 0, 0),
                    'secondary': RGBColor(255, 255, 255),
                    'accent': RGBColor(128, 128, 128)
                }
            }
            
            scheme = color_schemes.get(template_style, color_schemes['professional'])
            
            # 美化每张幻灯片
            for slide in prs.slides:
                # 设置背景
                background = slide.background
                fill = background.fill
                fill.solid()
                fill.fore_color.rgb = scheme['secondary']
                
                # 美化标题
                if slide.shapes.title:
                    title = slide.shapes.title
                    title.text_frame.paragraphs[0].font.size = Pt(32)
                    title.text_frame.paragraphs[0].font.bold = True
                    title.text_frame.paragraphs[0].font.color.rgb = scheme['primary']
            
            prs.save(ppt_path)
            
            return {
                'success': True,
                'file_path': ppt_path,
                'style': template_style,
                'message': 'PPT美化完成'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
