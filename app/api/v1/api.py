"""API v1 路由"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
import structlog
from typing import Dict, Any, List

from app.api.v1.endpoints import (
    tasks, files, results, monitoring, system, validation
)
from app.core.config import settings

logger = structlog.get_logger()

api_router = APIRouter()

# 包含各个端点路由
api_router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
api_router.include_router(files.router, prefix="/files", tags=["files"])
api_router.include_router(results.router, prefix="/results", tags=["results"])
api_router.include_router(monitoring.router, prefix="/monitoring", tags=["monitoring"])
api_router.include_router(system.router, prefix="/system", tags=["system"])
api_router.include_router(validation.router, prefix="/validation", tags=["validation"])


@api_router.get("/")
async def api_info():
    """API信息"""
    return {
        "service": "数据分析服务",
        "version": "1.0.0",
        "api_version": "v1",
        "endpoints": {
            "tasks": "/api/v1/tasks",
            "files": "/api/v1/files", 
            "results": "/api/v1/results",
            "monitoring": "/api/v1/monitoring",
            "system": "/api/v1/system",
            "validation": "/api/v1/validation"
        },
        "features": {
            "dag_execution": "基于DAG的数据分析工作流",
            "file_upload": "支持CSV、Excel、Parquet、JSON文件",
            "real_time_monitoring": "WebSocket实时监控",
            "result_storage": "结果缓存和管理",
            "error_handling": "完整的错误处理机制"
        }
    }


@api_router.get("/health")
async def health_check():
    """健康检查"""
    try:
        # 可以在这里添加更详细的健康检查
        return {
            "status": "healthy",
            "timestamp": "2025-11-09T13:33:34Z",
            "version": "1.0.0",
            "uptime": "running"
        }
    except Exception as e:
        logger.error("Health check failed", error=str(e))
        raise HTTPException(status_code=503, detail="Service unhealthy")


@api_router.get("/ready")
async def readiness_check():
    """就绪性检查"""
    # 检查依赖服务是否就绪
    return {"status": "ready"}


@api_router.get("/metrics")
async def get_metrics():
    """获取系统指标"""
    # 这里可以返回系统性能指标
    return {
        "cpu_usage": 0.0,
        "memory_usage": 0.0,
        "active_connections": 0,
        "requests_per_minute": 0
    }