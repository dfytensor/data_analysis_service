"""任务相关API端点"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
import structlog
import uuid
from typing import Dict, Any, List
from datetime import datetime
import asyncio
import json

from app.schemas import (
    TaskRequest, TaskResponse, TaskStatusResponse, DAGStatusResponse,
    TaskStatus, ErrorResponse, TaskUpdate, NodeUpdate
)
# 从正确的位置导入
from app.engine.scheduler.task_scheduler import task_scheduler
from app.engine.dag.dag_parser import DAGParser

logger = structlog.get_logger()
router = APIRouter()

# 全局DAG解析器
dag_parser = DAGParser()

# 活跃的WebSocket连接
active_connections: Dict[str, WebSocket] = {}


@router.post("/submit", response_model=TaskResponse)
async def submit_task(task_request: TaskRequest):
    """提交数据分析任务"""
    try:
        # 验证DAG配置（直接传递 DAGConfig 对象而不是字典）
        logger.info("Validating DAG structure", dag_id=task_request.dag_config.dag_id)
        is_valid = dag_parser.validate_dag_structure(task_request.dag_config)
        if not is_valid:
            logger.error("Invalid DAG configuration", dag_id=task_request.dag_config.dag_id)
            raise HTTPException(
                status_code=400, 
                detail="Invalid DAG configuration"
            )
        
        # 提交任务到调度器
        dag_id = await task_scheduler.submit_dag(task_request.dag_config.dict())
        
        # 创建响应
        response = TaskResponse(
            task_id=dag_id,  # Use the actual DAG ID as task ID
            dag_id=dag_id,
            status=TaskStatus.PENDING,
            message="Task submitted successfully",
            submitted_at=datetime.now()
        )
        
        logger.info("Task submitted", task_id=dag_id, dag_id=dag_id)
        
        return response
        
    except Exception as e:
        logger.error("Task submission failed", error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Task submission failed: {str(e)}"
        )


@router.get("/{task_id}/status", response_model=TaskStatusResponse)
async def get_task_status(task_id: str):
    """获取任务状态"""
    try:
        # 从任务调度器获取真实的任务状态
        dag_status = await task_scheduler.get_dag_status(task_id)
        
        # 获取节点状态
        node_statuses = []
        for node_id in dag_status.get("execution_order", []):
            node_status = await task_scheduler.get_task_status(task_id, node_id)
            if node_status:
                node_statuses.append({
                    "node_id": node_status["node_id"],
                    "status": node_status["status"],
                    "progress": 100.0 if node_status["status"] == "completed" else 0.0
                })
        
        response = TaskStatusResponse(
            task_id=task_id,
            dag_id=dag_status["dag_id"],
            status=TaskStatus(dag_status["status"]),
            progress_percentage=dag_status["progress_percentage"],
            started_at=task_scheduler.dag_start_time or datetime.now(),
            node_statuses=node_statuses
        )
        
        return response
        
    except Exception as e:
        logger.error("Failed to get task status", task_id=task_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get task status: {str(e)}"
        )


@router.get("/{task_id}/dag/status", response_model=DAGStatusResponse)
async def get_dag_status(task_id: str):
    """获取DAG状态"""
    try:
        # 从任务调度器获取真实的DAG状态
        dag_status = await task_scheduler.get_dag_status(task_id)
        
        response = DAGStatusResponse(
            dag_id=dag_status["dag_id"],
            total_nodes=dag_status["total_nodes"],
            completed_nodes=dag_status["completed_nodes"],
            failed_nodes=dag_status["failed_nodes"],
            running_nodes=dag_status["running_nodes"],
            progress_percentage=dag_status["progress_percentage"],
            status=TaskStatus(dag_status["status"]),
            execution_order=dag_status["execution_order"]
        )
        
        return response
        
    except Exception as e:
        logger.error("Failed to get DAG status", task_id=task_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get DAG status: {str(e)}"
        )


@router.delete("/{task_id}")
async def cancel_task(task_id: str):
    """取消任务"""
    try:
        # 从任务调度器取消任务
        success = await task_scheduler.cancel_dag(task_id)
        
        if success:
            return {"message": "Task cancelled successfully", "task_id": task_id}
        else:
            raise HTTPException(status_code=404, detail="Task not found")
            
    except Exception as e:
        logger.error("Task cancellation failed", task_id=task_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Task cancellation failed: {str(e)}"
        )


@router.post("/{task_id}/pause")
async def pause_task(task_id: str):
    """暂停任务"""
    # 实现任务暂停逻辑
    return {"message": "Task paused", "task_id": task_id}


@router.post("/{task_id}/resume")
async def resume_task(task_id: str):
    """恢复任务"""
    # 实现任务恢复逻辑
    return {"message": "Task resumed", "task_id": task_id}


@router.get("/", response_model=List[TaskStatusResponse])
async def list_tasks(
    status: str = None,
    limit: int = 100,
    offset: int = 0
):
    """获取任务列表"""
    try:
        # 从任务调度器获取真实的任务列表
        # 注意：这个实现需要根据实际的调度器状态来实现
        # 由于TaskScheduler目前没有list_tasks方法，我们暂时返回空列表
        # 在实际应用中，应该实现一个任务存储机制来跟踪所有提交的任务
        tasks = []
        
        # 过滤状态（如果指定）
        if status:
            tasks = [t for t in tasks if t.status == status]
        
        return tasks
        
    except Exception as e:
        logger.error("Failed to list tasks", error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list tasks: {str(e)}"
        )


@router.websocket("/ws/{task_id}")
async def websocket_endpoint(websocket: WebSocket, task_id: str):
    """WebSocket端点 - 实时任务监控"""
    await websocket.accept()
    active_connections[task_id] = websocket
    
    try:
        logger.info("WebSocket connection established", task_id=task_id)
        
        # 发送初始状态
        await send_task_update(websocket, task_id)
        
        # 保持连接并定期发送更新
        while True:
            try:
                # 定期发送任务状态更新
                await asyncio.sleep(5)  # 每5秒发送一次更新
                
                # 发送节点状态更新
                await send_node_update(websocket, task_id)
                
            except Exception as e:
                logger.error("WebSocket update failed", task_id=task_id, error=str(e))
                break
                
    except WebSocketDisconnect:
        logger.info("WebSocket connection closed", task_id=task_id)
    finally:
        # 清理连接
        if task_id in active_connections:
            del active_connections[task_id]


async def send_task_update(websocket: WebSocket, task_id: str):
    """发送任务状态更新"""
    try:
        # 获取真实的任务状态
        dag_status = await task_scheduler.get_dag_status(task_id)
        
        update = TaskUpdate(
            task_id=task_id,
            status=TaskStatus(dag_status["status"]),
            progress=dag_status["progress_percentage"],
            message="Task is running normally",
            timestamp=datetime.now()
        )
        
        await websocket.send_text(json.dumps(update.dict()))
        
    except Exception as e:
        logger.error("Failed to send task update", task_id=task_id, error=str(e))


async def send_node_update(websocket: WebSocket, task_id: str):
    """发送节点状态更新"""
    try:
        # 获取真实的节点状态
        dag_status = await task_scheduler.get_dag_status(task_id)
        
        # 简单示例：发送第一个正在运行的节点状态
        for node_id in dag_status.get("execution_order", []):
            node_status = await task_scheduler.get_task_status(task_id, node_id)
            if node_status and node_status["status"] == "running":
                update = NodeUpdate(
                    task_id=task_id,
                    node_id=node_id,
                    status="running",
                    progress=50.0,  # 简化处理
                    current_operation="Processing data",
                    timestamp=datetime.now()
                )
                
                await websocket.send_text(json.dumps(update.dict()))
                break
        
    except Exception as e:
        logger.error("Failed to send node update", task_id=task_id, error=str(e))


@router.post("/batch/submit")
async def batch_submit_tasks(
    tasks: List[TaskRequest],
    background_tasks: BackgroundTasks
):
    """批量提交任务"""
    try:
        submitted_tasks = []
        
        for i, task_request in enumerate(tasks):
            # 验证DAG配置（直接传递 DAGConfig 对象而不是字典）
            if not dag_parser.validate_dag_structure(task_request.dag_config):
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid DAG configuration for task {i+1}"
                )
            
            # 添加到后台任务
            background_tasks.add_task(
                process_batch_task,
                task_request.dag_config.dict()
            )
            
            submitted_tasks.append({
                "task_id": task_request.dag_config.dag_id,
                "dag_id": task_request.dag_config.dag_id,
                "status": "submitted"
            })
        
        logger.info("Batch tasks submitted", count=len(tasks))
        
        return {
            "message": "Batch tasks submitted successfully",
            "submitted_tasks": submitted_tasks
        }
        
    except Exception as e:
        logger.error("Batch task submission failed", error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Batch task submission failed: {str(e)}"
        )


async def process_batch_task(dag_config: Dict[str, Any]):
    """处理批量任务"""
    try:
        # 实际调用任务调度器执行任务
        logger.info("Processing batch task")
        
        await task_scheduler.submit_dag(dag_config)
        
    except Exception as e:
        logger.error("Batch task processing failed", error=str(e))


@router.get("/templates")
async def get_task_templates():
    """获取任务模板"""
    templates = [
        {
            "template_id": "simple_etl",
            "name": "简单ETL模板",
            "description": "数据提取-转换-加载的标准流程",
            "dag_config": {
                "dag_id": "simple_etl",
                "nodes": [
                    {
                        "node_id": "extract",
                        "operator_type": "data_input",
                        "parameters": {
                            "file_type": "csv",
                            "file_path": "input.csv"
                        }
                    },
                    {
                        "node_id": "transform",
                        "operator_type": "data_cleaning",
                        "parameters": {
                            "cleaning_operations": [
                                {
                                    "operation": "handle_missing",
                                    "strategy": "fill",
                                    "fill_value": 0
                                }
                            ]
                        },
                        "upstream_task_ids": ["extract"]
                    },
                    {
                        "node_id": "load",
                        "operator_type": "data_output",
                        "parameters": {
                            "output_format": "csv",
                            "output_path": "output.csv"
                        },
                        "upstream_task_ids": ["transform"]
                    }
                ]
            }
        }
    ]
    
    return {"templates": templates}