from fastapi import APIRouter, File, UploadFile
from pathlib import Path
from tenacity import sleep
from service.ocr import paddle_ocr_pdf, paddle_ocr_image  # 导入OCR处理函数
from dotenv import load_dotenv
import os
from config.logger_setup import logger

load_dotenv()
# 获取配置
DIR = Path(os.getenv("TEMP_DIR", "/work/project/ai-ocr/temp"))
DIR.mkdir(parents=True, exist_ok=True)
# 创建API路由器(FastAPI)
router = APIRouter()


# 验证接口
@router.get("/check")
async def read_root():
    return {"Hello ": "World!"}

# 健康检查接口
@router.get("/health")
async def health_check():
    return {"Hello,": "I am healthy!"}

'''PDF文件OCR接口'''
@router.post("/pdf_ocr")
async def pdf_ocr(file: UploadFile = File(...)):
    """
    处理PDF文件OCR
    :param file: 上传的PDF文件
    :param is_images_ocr: 是否对Markdown中的图片进行二次OCR
    :return: OCR结果
    """
    global path
    try:
        # 保存上传的文件
        path = DIR  / file.filename
        with open(path, "wb") as f:
            content = await file.read()
            f.write(content)

        # 调用OCR
        logger.debug(f"OCR开始: {path}")
        result = paddle_ocr_pdf(path)
        logger.debug(f"OCR结束: {path}")

        return {
            "success": True,
            "message": f"文件 [{file.filename}] OCR完成...",
            "data": result
        }

    except Exception as e:
        logger.error(f"文件OCR失败: {path}")
        return {
            "success": False,
            "message": f"处理失败: {str(e)}"
        }

    finally:
        # 清理临时文件
        # PaddleOCR的BUG,会一直占用文件，导致文件清理失败
        cleanup_file_with_retry(path)


'''图片OCR接口'''
@router.post("/image_ocr")
async def image_ocr(file: UploadFile = File(...)):
    """
    处理图片OCR
    :param file: 上传的图片
    :return: OCR结果
    """
    global path
    try:
        # 保存上传的图片
        path = DIR  / file.filename
        with open(path, "wb") as f:
            content = await file.read()
            f.write(content)

        # 调用OCR
        logger.debug(f"OCR开始: {path}")
        result = paddle_ocr_image(path)
        logger.debug(f"OCR结束: {path}")

        return {
            "success": True,
            "message": f"图片 [{file.filename}] OCR完成...",
            "data": result
        }

    except Exception as e:
        logger.error(f"图片OCR失败: {path}")
        return {
            "success": False,
            "message": f"处理失败: {str(e)}"
        }

    finally:
        # 清理临时图片
        cleanup_file_with_retry(path)


'''带重试机制的文件清理方法'''
def cleanup_file_with_retry(file_path: Path):
    if file_path.exists():
        max_retries = 3
        retry_count = 0

        while retry_count < max_retries:
            try:
                file_path.unlink()
                logger.debug(f"清理成功: {file_path}")
                return
            except PermissionError as e:
                retry_count += 1
                if retry_count < max_retries:
                    logger.warning(f"第{retry_count}次清理失败: {e}, 等待2秒后重试: {file_path}")
                    sleep(10)
                else:
                    logger.error(f"重试{max_retries}次后仍清理失败: {e}, 文件路径: {file_path}")
            except Exception as e:
                logger.error(f"清理文件时发生未知错误: {e}, 文件路径: {file_path}")
                break
