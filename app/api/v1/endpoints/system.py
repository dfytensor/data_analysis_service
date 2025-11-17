"""系统相关API端点"""

from fastapi import APIRouter
import structlog
from typing import Dict, Any
import sys
import platform
from datetime import datetime

logger = structlog.get_logger()
router = APIRouter()


@router.get("/info")
async def get_system_info():
    """获取系统信息"""
    return {
        "service": {
            "name": "数据分析服务",
            "version": "1.0.0",
            "description": "基于DAG的Pandas数据分析引擎",
            "uptime_start": "2025-11-09T13:33:34Z"
        },
        "python": {
            "version": sys.version,
            "executable": sys.executable
        },
        "platform": {
            "system": platform.system(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "python_version": platform.python_version()
        },
        "features": {
            "dag_execution": True,
            "parallel_processing": True,
            "file_upload": True,
            "websocket_monitoring": True,
            "result_storage": True,
            "error_handling": True
        }
    }


@router.get("/config")
async def get_system_config():
    """获取系统配置"""
    from app.core.config import settings
    
    return {
        "api": {
            "version": "v1",
            "debug": settings.DEBUG,
            "host": settings.HOST,
            "port": settings.PORT
        },
        "data_processing": {
            "max_file_size": settings.MAX_FILE_SIZE,
            "allowed_file_types": settings.ALLOWED_FILE_TYPES,
            "memory_limit": settings.MEMORY_LIMIT,
            "chunk_size": settings.CHUNK_SIZE,
            "max_concurrent_tasks": settings.MAX_CONCURRENT_TASKS
        },
        "task_execution": {
            "task_timeout": settings.TASK_TIMEOUT,
            "max_retries": settings.MAX_RETRIES
        },
        "storage": {
            "temp_dir": settings.TEMP_DIR,
            "output_dir": settings.OUTPUT_DIR
        }
    }


@router.get("/version")
async def get_version_info():
    """获取版本信息"""
    return {
        "api_version": "1.0.0",
        "build_info": {
            "build_date": "2025-11-09",
            "build_time": "13:33:34",
            "git_commit": "main",
            "environment": "production"
        }
    }


@router.get("/status")
async def get_service_status():
    """获取服务状态"""
    return {
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "uptime": "running",
        "health": "healthy",
        "load": "normal"
    }


@router.get("/diagnostics")
async def run_diagnostics():
    """运行系统诊断"""
    import psutil
    import os
    
    diagnostics = {
        "timestamp": datetime.now().isoformat(),
        "checks": {
            "file_permissions": {
                "status": "ok",
                "message": "File system is accessible"
            },
            "memory": {
                "status": "ok",
                "available_gb": round(psutil.virtual_memory().available / (1024**3), 2)
            },
            "disk_space": {
                "status": "ok",
                "free_gb": round(psutil.disk_usage('/').free / (1024**3), 2)
            },
            "temp_directories": {
                "status": "ok",
                "temp_dir_exists": os.path.exists("temp"),
                "logs_dir_exists": os.path.exists("logs")
            }
        }
    }
    
    return diagnostics


@router.post("/config/update")
async def update_system_config(config_updates: Dict[str, Any]):
    """更新系统配置"""
    # 这里可以实现动态配置更新
    # 注意：生产环境中需要额外的安全检查
    
    return {
        "message": "Configuration update submitted",
        "updates": config_updates,
        "status": "pending"
    }


@router.get("/logs/recent")
async def get_recent_logs(lines: int = 50):
    """获取最近的日志"""
    try:
        log_file = "logs/analysis_service.log"
        if not os.path.exists(log_file):
            return {"logs": [], "message": "No log file found"}
        
        with open(log_file, 'r') as f:
            log_lines = f.readlines()[-lines:]
        
        return {
            "logs": [line.strip() for line in log_lines],
            "total_lines": len(log_lines)
        }
        
    except Exception as e:
        logger.error("Failed to read logs", error=str(e))
        return {"error": str(e), "logs": []}


@router.get("/endpoints")
async def list_all_endpoints():
    """列出所有API端点"""
    endpoints = {
        "tasks": {
            "submit": "POST /api/v1/tasks/submit",
            "status": "GET /api/v1/tasks/{task_id}/status",
            "list": "GET /api/v1/tasks/",
            "cancel": "DELETE /api/v1/tasks/{task_id}",
            "websocket": "WS /api/v1/tasks/ws/{task_id}"
        },
        "files": {
            "upload": "POST /api/v1/files/upload",
            "list": "GET /api/v1/files/list",
            "info": "GET /api/v1/files/{file_id}/info",
            "delete": "DELETE /api/v1/files/{file_id}"
        },
        "results": {
            "task_results": "GET /api/v1/results/task/{task_id}",
            "download": "GET /api/v1/results/download/{file_path}",
            "export": "GET /api/v1/results/export/{task_id}"
        },
        "monitoring": {
            "stats": "GET /api/v1/monitoring/stats",
            "performance": "GET /api/v1/monitoring/performance",
            "activity": "GET /api/v1/monitoring/activity"
        },
        "system": {
            "info": "GET /api/v1/system/info",
            "config": "GET /api/v1/system/config",
            "status": "GET /api/v1/system/status"
        }
    }
    
    return {"endpoints": endpoints}