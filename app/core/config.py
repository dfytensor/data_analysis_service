"""
应用配置管理
"""

from pydantic_settings import BaseSettings
from typing import Optional, List
import os


class Settings(BaseSettings):
    """应用配置类"""
    
    # API配置
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "数据分析服务"
    
    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False
    
    # 数据处理配置
    MAX_FILE_SIZE: int = 100 * 1024 * 1024  # 100MB
    ALLOWED_FILE_TYPES: List[str] = [".csv", ".xlsx", ".xls", ".parquet", ".json"]
    TEMP_DIR: str = "temp"
    OUTPUT_DIR: str = "output"
    
    # 内存管理
    MEMORY_LIMIT: str = "2GB"
    CHUNK_SIZE: int = 10000
    MAX_CONCURRENT_TASKS: int = 4
    
    # 任务配置
    TASK_TIMEOUT: int = 3600  # 1小时
    MAX_RETRIES: int = 3
    CLEANUP_INTERVAL: int = 300  # 5分钟清理一次临时文件
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/analysis_service.log"
    ENABLE_FILE_LOGGING: bool = True
    
    # 监控配置
    ENABLE_METRICS: bool = True
    METRICS_PORT: int = 9090
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# 创建全局配置实例
settings = Settings()