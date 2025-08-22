from fastapi import APIRouter, File, UploadFile
from fastapi.responses import JSONResponse
from pathlib import Path
from service.ocr import paddle_ocr  # 导入OCR处理函数
from dotenv import load_dotenv
import os
from config.logger_setup import logger

load_dotenv()
# 获取配置
DIR = Path(os.getenv("TEMP_DIR", "E:/OCR/temp"))
DIR.mkdir(parents=True, exist_ok=True)
# 创建API路由器(FastAPI)
router = APIRouter()


'''
    OCR接口
'''
@router.post("/ocr")
async def ocr(file: UploadFile = File(...)):
    global path
    try:
        # 保存上传的文件
        path = DIR  / file.filename
        with open(path, "wb") as f:
            content = await file.read()
            f.write(content)

        # 调用OCR
        logger.debug(f"OCR开始: {path}")
        result = paddle_ocr(path)
        logger.debug(f"OCR结束: {path}")

        return JSONResponse(content={
            "status": "success",
            "result": result,
            "message": f"文件 {file.filename} OCR完成..."
        })

    except Exception as e:
        logger.error(f"文件OCR失败: {path}")
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": f"处理失败: {str(e)}"}
        )

    finally:
        # 清理临时文件
        if path.exists():
            path.unlink()

