from contextlib import asynccontextmanager
from fastapi import FastAPI
import uvicorn
import os
from inf import interface
from dotenv import load_dotenv
from service.ocr import initialize_ocr_line
from config.logger_setup import logger


# 生命周期处理器
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 初始化本地模型,避免重复加载
    logger.debug("模型初始化开始...")
    initialize_ocr_line()
    logger.debug("模型初始化完成...")

    yield

# 创建应用
app = FastAPI(lifespan=lifespan)
app.include_router(interface.router, prefix="/python")
load_dotenv()


'''
    启动应用
'''
if __name__ == "__main__":
    logger.debug(f"临时目录: {os.getenv('TEMP_DIR', 'E:/OCR/temp')}")
    logger.debug(f"输出目录: {os.getenv('OUTPUT_DIR', 'E:/OCR/output')}")
    logger.debug(f"日志目录: {os.getenv('LOG_DIR', 'E:/OCR/logs')}")
    # 运行应用
    uvicorn.run(app, host="0.0.0.0", port=8000)
