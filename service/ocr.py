from pathlib import Path
from datetime import datetime
import threading
import os
import uuid
from PIL import Image
import numpy as np
from paddleocr import PPStructureV3
from dotenv import load_dotenv
from config.logger_setup import logger

load_dotenv()

# OCR输出目录
DIR = Path(os.getenv("OUTPUT_DIR", "/work/project/ai-ocr/output"))
DIR.mkdir(parents=True, exist_ok=True)

# 是否对Markdown中的图片进行二次OCR
IS_PROCESS_MARKDOWN_IMAGES= os.getenv("IS_PROCESS_MARKDOWN_IMAGES", "False").lower() == 'true'

# 模型实例(全局)
line = None
ocr_lock = threading.Lock()



'''
    初始化模型的方法
'''
def initialize_ocr_line():
    global line
    if line is None:
        line = PPStructureV3(
            # 文本检测模型
            text_detection_model_dir=os.getenv("TEXT_DET_MODEL_DIR", "/work/project/ai-ocr/official_models/PP-OCRv5_server_det_infer"),
            # 文本识别模型
            text_recognition_model_dir=os.getenv("TEXT_REC_MODEL_DIR", "/work/project/ai-ocr/official_models/PP-OCRv5_server_rec_infer"),
            # 文本行方向分类模型
            textline_orientation_model_dir=os.getenv("TEXTLINE_ORIENTATION_MODEL_DIR", "/work/project/ai-ocr/official_models/PP-LCNet_x1_0_textline_ori_infer"),
            # 密文识别相关模型(OCRv5不支持，StructureV3支持)
            seal_text_detection_model_dir=os.getenv("SEAL_MODEL_DIR", "/work/project/ai-ocr/official_models/PP-OCRv4_server_seal_det_infer"),
            # 图表识别模型(OCRv5不支持，StructureV3支持)
            chart_recognition_model_dir=os.getenv("CHART_MODEL_DIR", "/work/project/ai-ocr/official_models/PP-Chart2Table_infer"),
            # 表格识别模型(OCRv5不支持，StructureV3支持)
            wired_table_structure_recognition_model_dir=os.getenv("WIRED_TABLE_MODEL_DIR",  "/work/project/ai-ocr/official_models/SLANeXt_wired_infer"),
            wireless_table_structure_recognition_model_dir=os.getenv("WIRELESS_TABLE_MODEL_DIR", "/work/project/ai-ocr/official_models/SLANet_plus_infer"),
            table_classification_model_dir=os.getenv("TABLE_CLS_MODEL_DIR", "/work/project/ai-ocr/official_models/PP-LCNet_x1_0_table_cls_infer"),
            wired_table_cells_detection_model_dir=os.getenv("WIRED_TABLE_CELLS_MODEL_DIR", "/work/project/ai-ocr/official_models/RT-DETR-L_wired_table_cell_det_infer"),
            wireless_table_cells_detection_model_dir=os.getenv("WIRELESS_TABLE_CELLS_MODEL_DIR", "/work/project/ai-ocr/official_models/RT-DETR-L_wireless_table_cell_det_infer"),
            # 文档预处理(版面分析模型路径，用于识别文档中的文本区域、图片、表格等元素位置)
            # doc_orientation_classify_model_dir=os.getenv("DOC_ORI_MODEL_DIR", "/work/project/ai-ocr/official_models/orientation"),
            # 布局检测模型(OCRv5不支持，StructureV3支持)
            # layout_detection_model_dir=os.getenv("LAYOUT_MODEL_DIR", "/work/project/ai-ocr/official_models/PP-LCNet_x1_0_doc_ori_infer"),
            # 功能开关
            use_doc_orientation_classify=True,  # 是否启用文档方向分类
            use_doc_unwarping=False,            # 是否启用文档图像矫正
            # use_textline_orientation=True,      # 是否启用文本行方向分类
            use_region_detection=True,          # 是否启用区域检测(OCRv5不支持，StructureV3支持)
            use_table_recognition=True,         # 是否启用表格识别(OCRv5不支持，StructureV3支持)
            use_chart_recognition=True,         # 是否启用图表识别(OCRv5不支持，StructureV3支持)
            use_formula_recognition=False,      # 是否启用公式识别(OCRv5不支持，StructureV3支持)
            use_seal_recognition=False,         # 是否启用密文识别(OCRv5不支持，StructureV3支持)

        )


'''PDF文件的OCR'''
def paddle_ocr_pdf(input: Path):
    global line
    with ocr_lock:
        if line is None:
            initialize_ocr_line()

    thread_id = f"线程[{threading.get_ident()}] "
    input_path_str = str(input.absolute())

    # 验证 MinIO 客户端
    # if not minio_client:
    #     raise Exception("MinIO 客户端未初始化")

    # 生成文件ID
    now = datetime.now()
    date_str = now.strftime('%Y%m%d')
    uuid_part = uuid.uuid4().hex[:8].upper()
    file_id = f"{date_str}{uuid_part}"

    try:
        # 导出配置并执行OCR预测
        # line.export_paddlex_config_to_yaml("PP-StructureV3.yaml")
        output = line.predict(input=input_path_str)
        if not output:
            logger.error(f"{thread_id}文件[{input_path_str}]OCR结果为空")
            raise Exception("OCR结果为空，请检查文件格式是否支持")

        markdown_list = []
        markdown_images = []
        final_images = []
        for res in output:
            md_info = res.markdown
            markdown_list.append(md_info)
            markdown_images.append(md_info.get("markdown_images", {}))

        # 原始markdown文本
        markdown_texts = line.concatenate_markdown_pages(markdown_list)
        logger.debug(f"OCR后内容(markdown): {markdown_texts}")

        # 根据环境，判断是否处理Markdown中的图片
        if IS_PROCESS_MARKDOWN_IMAGES:
            # 处理Markdown中的图片,进行二次OCR
            processed_markdown = process_markdown_images(markdown_texts, markdown_images, final_images, file_id, thread_id)
        else:
            # 不对Markdown中的图片,进行二次OCR(但是要更换markdown_texts中的图片路径，加上唯一标识)
            processed_markdown = add_unique_identifier_to_images(markdown_texts, file_id)
            final_images = markdown_images

        mkd_file_path = DIR / f"{Path(input).stem}_{file_id}.md"
        mkd_file_path.parent.mkdir(parents=True, exist_ok=True)
        with open(mkd_file_path, "w", encoding="utf-8") as f:
            f.write(processed_markdown)  # 使用处理后的markdown

        # 上传markdown文件到MinIO
        # markdown_file_url = upload_to_minio(mkd_file_path, "markdown_files")

        # 保存Markdown中的图片
        for item in final_images:
            if item:
                for path, image in item.items():
                    # 为图片文件名添加UUID后缀,存到文件夹中
                    path_obj = Path(path)
                    new_path = path_obj.parent / f"{path_obj.stem}_{file_id}{path_obj.suffix}"
                    file_path = DIR / new_path
                    file_path.parent.mkdir(parents=True, exist_ok=True)
                    image.save(file_path)

        logger.debug(f"线程:{thread_id}, 文件：[{input_path_str}], 结果：/n {processed_markdown}")
        return {
            "input": str(input.name),
            "markdown_file_url": markdown_file_url, # MinIO中的文件URL
            "markdown_text": processed_markdown,    # 最终的Markdown文本
        }
    except Exception as e:
        logger.error(f"{thread_id} - 文件[{input_path_str}]OCR处理失败，错误:{str(e)}")
        raise e


'''图片的OCR'''
def paddle_ocr_image(input: Path):
    """
    专门处理图片的OCR方法

    Args:
        input (Path): 输入图片路径

    Returns:
        dict: OCR处理结果，包含文本内容、图片路径等信息
    """
    global line
    with ocr_lock:
        if line is None:
            initialize_ocr_line()

    thread_id = f"线程[{threading.get_ident()}] "
    input_path_str = str(input.absolute())

    # 验证 MinIO 客户端
    #if not minio_client:
    #    raise Exception("MinIO 客户端未初始化")

    # 生成文件ID
    now = datetime.now()
    date_str = now.strftime('%Y%m%d')
    uuid_part = uuid.uuid4().hex[:8].upper()
    file_id = f"{date_str}{uuid_part}"

    try:
        # 执行OCR预测
        output = line.predict(input=input_path_str)
        if not output:
            logger.error(f"{thread_id}文件[{input_path_str}]OCR结果为空")
            raise Exception("OCR结果为空，请检查图片格式是否支持或图片是否清晰")

        # 处理输出结果
        html_text = None
        markdown_file_path = None
        # 生成唯一文件名后缀
        for res in output:
            html_text = str(res.markdown.get("markdown_texts"))     # html格式的文本
            markdown_file_path = DIR / f"{input.stem}_{file_id}.md" # 使用带UUID后缀的文件名保存markdown
            res.save_to_markdown(save_path=markdown_file_path)      # 保存当前图像的markdown格式的结果
        logger.debug(f"图片OCR处理完成，开始上传图片到MinIO - 线程:{thread_id}, 文件:[{input_path_str}]")

        # 上传markdown文件到MinIO
        # markdown_file_url = None
        # if markdown_file_path and markdown_file_path.exists():
        #     markdown_file_url = upload_to_minio(markdown_file_path, "markdown_files")

        return {
            "input": str(input.name),
            "markdown_file_url": markdown_file_path,                                         # 文件路劲，或者上传到MinIO中的文件URL
            "html_text": html_text,
        }

    except Exception as e:
        logger.error(f"{thread_id} - 图片[{input_path_str}]OCR处理失败, 错误:{str(e)}")
        raise  e


def process_markdown_images(original_markdown: str, markdown_images: list, final_images: list, file_id: str, thread_id: str):
    """
    处理markdown中的图片，对图片进行OCR并将结果替换到原位置
    """
    # 匹配HTML格式的图片标签，如 <img src="..." alt="..." width="..." />
    image_pattern = r'<img\s+src=["\']([^"\']+)["\'].*?/>'

    def replace_image_with_ocr_text(match):
        full_match = match.group(0)
        image_path = match.group(1)

        # 尝试找到对应的图片对象
        image_obj = None
        for img_dict in markdown_images:
            if image_path in img_dict:
                image_obj = img_dict[image_path]
                break

        if image_obj is not None:
            try:
                # 对图片进行OCR
                if isinstance(image_obj, Image.Image):
                    # 如果是PIL Image对象
                    image_array = np.array(image_obj)
                    ocr_result = line.predict(input=image_array)
                else:
                    # 如果是文件路径
                    ocr_result = line.predict(input=image_path)

                if ocr_result:
                    for res in ocr_result:
                        md_info = res.markdown
                        final_images.append(md_info.get("markdown_images", {}))

                    # 提取OCR识别出的文本，并替换原来的图片引用
                    ocr_text = extract_text_from_ocr_result(ocr_result)

                    # 修改ocr_text中的图片引用，使用唯一标识符
                    def replace_img_src_in_ocr_text(ocr_match):
                        ocr_img_path = ocr_match.group(1)
                        ocr_img_path_obj = Path(ocr_img_path)
                        new_ocr_img_path = f"imgs/{ocr_img_path_obj.stem}_{file_id}{ocr_img_path_obj.suffix}"
                        # 替换src属性的值
                        updated_match = ocr_match.group(0).replace(ocr_img_path, new_ocr_img_path)
                        return updated_match

                    # 对ocr_text中的图片引用也进行唯一标识符处理
                    ocr_text = re.sub(image_pattern, replace_img_src_in_ocr_text, ocr_text)
                    logger.debug(f"{thread_id}图片[{image_path}]OCR识别结果: {ocr_text}")

                    # 返回OCR文本替换图片引用
                    return f"\n{ocr_text}\n"
                else:
                    logger.warning(f"{thread_id}图片[{image_path}]OCR识别结果为空")
                    return full_match  # 如果OCR失败，返回原图片引用
            except Exception as e:
                logger.error(f"{thread_id}处理图片[{image_path}]OCR时出错: {str(e)}")
                return full_match  # 出错时返回原图片引用
        else:
            # 图片对象未找到，返回原引用
            return full_match

    # 替换markdown中的所有图片引用
    processed_markdown = re.sub(image_pattern, replace_image_with_ocr_text, original_markdown)

    return processed_markdown


def extract_text_from_ocr_result(ocr_result):
    """
    从OCR结果中提取纯文本
    """
    if not ocr_result:
        return ""

    text_parts = []
    for res in ocr_result:
        if hasattr(res, 'markdown') and isinstance(res.markdown, dict):
            # 获取markdown文本
            markdown_text = res.markdown.get('markdown_texts', '')
            if markdown_text:
                text_parts.append(str(markdown_text))
        elif hasattr(res, 'res') and isinstance(res.res, list):
            # 如果是文本检测识别结果
            for item in res.res:
                if 'text' in item:
                    text_parts.append(item['text'])

    return '\n'.join(text_parts)


def add_unique_identifier_to_images(markdown_text: str, file_id: str):
    """
    为Markdown文本中的图片路径添加唯一标识符
    """
    # 匹配HTML格式的图片标签，如 <img src="..." alt="..." width="..." />
    image_pattern = r'<img\s+src=["\']([^"\']+)["\'].*?/>'

    def replace_img_path(match):
        full_match = match.group(0)
        img_path = match.group(1)

        # 解析图片路径，添加唯一标识符
        img_path_obj = Path(img_path)
        new_img_path = f"imgs/{img_path_obj.stem}_{file_id}{img_path_obj.suffix}"
        file_path = DIR / new_img_path
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # 替换src属性的值
        updated_match = full_match.replace(img_path, new_img_path)
        return updated_match

    # 替换markdown中的所有图片引用
    processed_markdown = re.sub(image_pattern, replace_img_path, markdown_text)

    return processed_markdown
