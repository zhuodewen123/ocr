import logging
import logging.handlers
import os
from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime

# 加载环境变量
load_dotenv()

def setup_logger(name=None):
    # 从环境变量获取配置
    log_dir = Path(os.getenv("LOG_DIR", "E:/OCR/logs"))
    log_level = os.getenv("LOG_LEVEL", "DEBUG").upper()
    rotation_days = int(os.getenv("LOG_ROTATION_DAYS", 30))
    backup_count = int(os.getenv("LOG_BACKUP_COUNT", 90))
    log_format = os.getenv("LOG_FORMAT", '%(asctime)s [%(levelname)-8s] [%(name)s:%(lineno)d] - %(message)s')
    console_log = os.getenv("CONSOLE_LOG", "True").lower() == "true"
    file_log = os.getenv("FILE_LOG", "True").lower() == "true"

    log_dir.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, log_level, logging.DEBUG))

    if name is None:    # 根记录器
        logger.propagate = False
    else:               # 子记录器
        logger.propagate = True

    if logger.hasHandlers():
        logger.handlers.clear()

    # 创建格式化器
    formatter = logging.Formatter(log_format)

    # 添加文件处理器(日志轮转)
    if file_log:
        current_date = datetime.now().strftime("%Y%m%d")
        log_file = log_dir / f"ocr_service_{current_date}.log"

        # 配置时间轮转处理器（每天轮转，保留90天）
        file_handler = logging.handlers.TimedRotatingFileHandler(
            log_file,
            when="D",                   # 按天轮转
            interval=1,                 # 每1天轮转一次
            backupCount=backup_count,   # 保留的备份文件数量
            encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        file_handler.setLevel(getattr(logging, log_level, logging.DEBUG))
        logger.addHandler(file_handler)

        current_log_file = log_dir / "ocr.log"
        current_file_handler = logging.FileHandler(
            current_log_file,
            mode="a",
            encoding="utf-8"
        )
        current_file_handler.setFormatter(formatter)
        current_file_handler.setLevel(getattr(logging, log_level, logging.DEBUG))
        logger.addHandler(current_file_handler)

    # 添加控制台处理器
    if console_log:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.setLevel(getattr(logging, log_level, logging.DEBUG))
        logger.addHandler(console_handler)

    # 记录配置信息
    logger.debug(f"日志已初始化 - 级别: {log_level}, 目录: {log_dir}")
    logger.debug(f"日志轮转: 每 {rotation_days} 天轮转, 保留 {backup_count} 个备份")

    return logger


# 创建日志记录器
logger = setup_logger()

