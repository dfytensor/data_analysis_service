"""监控相关API端点"""

from fastapi import APIRouter
import structlog
from typing import Dict, Any
from datetime import datetime

from app.schemas import SystemStats

logger = structlog.get_logger()
router = APIRouter()


@router.get("/stats")
async def get_system_stats():
    """获取系统统计"""
    try:
        # 模拟系统统计
        stats = SystemStats(
            active_tasks=5,
            completed_tasks=150,
            failed_tasks=3,
            total_files=45,
            total_memory_usage=1024*1024*100,  # 100MB
            uptime=3600  # 1小时
        )
        
        return stats.dict()
        
    except Exception as e:
        logger.error("Failed to get system stats", error=str(e))
        return {"error": str(e)}


@router.get("/performance")
async def get_performance_metrics():
    """获取性能指标"""
    try:
        import psutil
        
        # 获取系统性能指标
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        return {
            "timestamp": datetime.now().isoformat(),
            "cpu": {
                "usage_percent": cpu_percent,
                "cores": psutil.cpu_count()
            },
            "memory": {
                "total": memory.total,
                "available": memory.available,
                "used": memory.used,
                "usage_percent": memory.percent
            },
            "disk": {
                "total": disk.total,
                "used": disk.used,
                "free": disk.free,
                "usage_percent": (disk.used / disk.total) * 100
            }
        }
        
    except Exception as e:
        logger.error("Failed to get performance metrics", error=str(e))
        return {"error": str(e)}


@router.get("/activity")
async def get_recent_activity():
    """获取最近活动"""
    activities = [
        {
            "timestamp": datetime.now().isoformat(),
            "type": "task_completed",
            "description": "Task dag_example_123 completed successfully",
            "task_id": "task_123"
        },
        {
            "timestamp": datetime.now().isoformat(),
            "type": "file_uploaded", 
            "description": "File sales_data.csv uploaded",
            "file_id": "file_456"
        },
        {
            "timestamp": datetime.now().isoformat(),
            "type": "task_started",
            "description": "Task dag_analysis_789 started",
            "task_id": "task_789"
        }
    ]
    
    return {"activities": activities}


@router.get("/alerts")
async def get_system_alerts():
    """获取系统告警"""
    alerts = [
        {
            "id": "alert_1",
            "level": "warning",
            "message": "High memory usage detected",
            "timestamp": datetime.now().isoformat(),
            "resolved": False
        }
    ]
    
    return {"alerts": alerts}


@router.get("/health/detailed")
async def get_detailed_health():
    """获取详细健康信息"""
    import psutil
    
    checks = {
        "database": {"status": "healthy", "response_time": 0.01},
        "file_system": {"status": "healthy", "space_available": psutil.disk_usage('/').free},
        "memory": {"status": "healthy" if psutil.virtual_memory().percent < 80 else "warning"},
        "cpu": {"status": "healthy" if psutil.cpu_percent() < 80 else "warning"}
    }
    
    overall_status = "healthy" if all(
        check["status"] == "healthy" for check in checks.values()
    ) else "degraded"
    
    return {
        "overall_status": overall_status,
        "checks": checks,
        "timestamp": datetime.now().isoformat()
    }