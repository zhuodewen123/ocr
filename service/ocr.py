from pathlib import Path
import threading
import os
from paddleocr import PPStructureV3
from dotenv import load_dotenv
from config.logger_setup import logger

load_dotenv()
# 获取配置
DIR = Path(os.getenv("OUTPUT_DIR", "E:/OCR/output"))
DIR.mkdir(parents=True, exist_ok=True)
# 模型实例(全局)
line = None



'''
    初始化模型的方法
'''
def initialize_ocr_line():
    global line
    if line is None:
        line = PPStructureV3(
            # 这里可以添加模型参数
        )


'''
    开始进行OCR
'''
def paddle_ocr(input: Path):
    global line
    thread_id = f"线程【{threading.get_ident()}】 "
    input_path_str = str(input.absolute())
    line.export_paddlex_config_to_yaml("PP-StructureV3.yaml")
    output = line.predict(input=input_path_str)
    if not output:
        return {
            "status": "error",
            "message": "OCR结果为空，请检查文件格式是否支持"
        }
    markdown_list = []
    markdown_images = []
    for res in output:
        md_info = res.markdown
        markdown_list.append(md_info)
        markdown_images.append(md_info.get("markdown_images", {}))
    markdown_texts = line.concatenate_markdown_pages(markdown_list)
    logger.debug(f"OCR后内容(markdown): {markdown_texts}")
    mkd_file_path = DIR / f"{Path(input).stem}.md"
    mkd_file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(mkd_file_path, "w", encoding="utf-8") as f:
        f.write(markdown_texts)
    # 保存处理过程中的图片
    for item in markdown_images:
        if item:
            for path, image in item.items():
                file_path = DIR / path
                file_path.parent.mkdir(parents=True, exist_ok=True)
                image.save(file_path)
    # 结果列表
    cleaned_markdown_list = []
    for page_info in markdown_list:
        # 创建页面信息的副本
        cleaned_page = page_info.copy()
        # 移除图像对象字段
        cleaned_page.pop("markdown_images", None)
        cleaned_markdown_list.append(cleaned_page)
    logger.debug(f"线程:{thread_id}, 文件：{input_path_str}, 结果:{cleaned_markdown_list}")
    return {
        "input": str(input.name),
        "markdown_file": str(mkd_file_path),
        "markdown_list": cleaned_markdown_list,  # 包含每页的详细信息
        "images_count": len(markdown_images)
    }
