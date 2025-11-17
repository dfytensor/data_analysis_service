"""任务调度器 - 管理任务执行顺序和资源分配"""

from typing import List, Dict, Any, Set, Optional
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from enum import Enum
import structlog
from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path

from app.engine.dag.dag_parser import DAGParser, DAGConfig
from app.engine.executor.node_executor import NodeExecutor, ExecutionContext

logger = structlog.get_logger()

# Global instance for use across the application
task_scheduler = None

class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRYING = "retrying"


@dataclass
class Task:
    """任务数据类"""
    node_id: str
    status: TaskStatus
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    result: Optional[Any] = None
    execution_time: float = 0.0
    output_files: List[str] = None
    
    def __post_init__(self):
        if self.output_files is None:
            self.output_files = []


class TaskScheduler:
    """任务调度器"""
    
    def __init__(self, max_concurrent_tasks: int = 4):
        global task_scheduler
        task_scheduler = self
        
        self.max_concurrent_tasks = max_concurrent_tasks
        self.dag_parser = DAGParser()
        self.node_executor = NodeExecutor()
        self.tasks: Dict[str, Task] = {}
        self.completed_nodes: Set[str] = set()
        self.failed_nodes: Set[str] = set()
        self.cancelled_nodes: Set[str] = set()
        self.executor = ThreadPoolExecutor(max_workers=max_concurrent_tasks)
        self._lock = asyncio.Lock()
        self.dag_start_time: Optional[datetime] = None
        self.dag_end_time: Optional[datetime] = None
        self.dag_id: Optional[str] = None
        # Shared execution context for all nodes in a DAG
        self.execution_context = ExecutionContext()
        
    async def submit_dag(self, dag_config: Dict[str, Any]) -> str:
        """提交DAG任务"""
        try:
            # 将字典转换为DAGConfig对象
            dag_config_obj = DAGConfig(**dag_config)
            
            # 验证DAG结构
            if not self.dag_parser.validate_dag_structure(dag_config_obj):
                raise ValueError("Invalid DAG structure")
            
            # 获取执行顺序
            execution_order = self.dag_parser.topological_sort(dag_config_obj)
            
            # 初始化任务
            for node in dag_config_obj.nodes:
                self.tasks[node.node_id] = Task(
                    node_id=node.node_id,
                    status=TaskStatus.PENDING
                )
            
            self.dag_id = dag_config_obj.dag_id
            
            logger.info(
                "DAG submitted successfully",
                dag_id=dag_config_obj.dag_id,
                total_nodes=len(dag_config_obj.nodes),
                execution_order=execution_order
            )
            
            # 异步执行DAG
            asyncio.create_task(self._execute_dag(dag_config_obj, execution_order))
            
            return dag_config_obj.dag_id
            
        except Exception as e:
            logger.error("Failed to submit DAG", error=str(e))
            raise
    
    async def _execute_dag(self, dag_config: DAGConfig, execution_order: List[str]):
        """执行DAG"""
        try:
            # 记录DAG开始时间
            self.dag_start_time = datetime.now()
            
            # 异步执行所有任务
            for node_id in execution_order:
                await self._execute_node(dag_config, node_id)
                
            # 标记DAG完成
            self.completed_nodes.update(self.tasks.keys())
            
            # 记录DAG结束时间
            self.dag_end_time = datetime.now()
            dag_execution_time = (self.dag_end_time - self.dag_start_time).total_seconds()
            
            logger.info("DAG execution completed", 
                       dag_id=dag_config.dag_id,
                       execution_time=dag_execution_time)
            
        except Exception as e:
            logger.error("DAG execution failed", error=str(e))
    
    async def _execute_node(self, dag_config: DAGConfig, node_id: str):
        """执行单个节点"""
        async with self._lock:
            if node_id in self.completed_nodes or node_id in self.failed_nodes:
                return  # 节点已执行过
            
            task = self.tasks[node_id]
            task.status = TaskStatus.RUNNING
            task.start_time = datetime.now()
        
        try:
            logger.info("Starting node execution", node_id=node_id)
            
            # 获取节点配置
            node_config = self.dag_parser.get_node_config(dag_config, node_id)
            if not node_config:
                raise ValueError(f"Node config not found: {node_id}")
            
            # 在执行上下文中设置当前节点ID，以便在operator中使用
            self.execution_context.set_metadata("current_node_id", node_id)
            
            # 执行节点（使用NodeExecutor执行实际操作）
            execution_result = await self.node_executor.execute_node(
                node_config=node_config.dict() if hasattr(node_config, 'dict') else node_config,
                context=self.execution_context
            )
            
            # 收集输出文件信息
            output_files = []
            if execution_result and 'output_files' in execution_result:
                output_files = execution_result['output_files']
            
            # 更新任务状态
            async with self._lock:
                task.status = TaskStatus.COMPLETED
                task.end_time = datetime.now()
                if task.start_time:
                    task.execution_time = (task.end_time - task.start_time).total_seconds()
                task.result = execution_result
                task.output_files = output_files
                self.completed_nodes.add(node_id)
            
            logger.info(
                "Node completed successfully",
                node_id=node_id,
                execution_time=task.execution_time,
                output_files=output_files
            )
            
        except Exception as e:
            await self._handle_node_error(task, node_id, e)
    
    async def _handle_node_error(self, task: Task, node_id: str, error: Exception):
        """处理节点错误"""
        async with self._lock:
            task.error_message = str(error)
            
            # 检查是否需要重试
            max_retries = 3
            if task.retry_count < max_retries:
                task.status = TaskStatus.RETRYING
                task.retry_count += 1
                logger.warning(
                    "Retrying node execution",
                    node_id=node_id,
                    retry_count=task.retry_count,
                    error=str(error)
                )
                
                # 延迟重试
                await asyncio.sleep(2 ** task.retry_count)
                
                # 重新执行（这里需要重新获取dag_config）
                # await self._execute_node(dag_config, node_id)
            else:
                task.status = TaskStatus.FAILED
                task.end_time = datetime.now()
                self.failed_nodes.add(node_id)
                
                logger.error(
                    "Node execution failed after all retries",
                    node_id=node_id,
                    error=str(error)
                )
    
    async def get_task_status(self, dag_id: str, node_id: str) -> Optional[Dict[str, Any]]:
        """获取任务状态"""
        task = self.tasks.get(node_id)
        if not task:
            return None
        
        return {
            "node_id": task.node_id,
            "status": task.status.value,
            "start_time": task.start_time.isoformat() if task.start_time else None,
            "end_time": task.end_time.isoformat() if task.end_time else None,
            "execution_time": task.execution_time,
            "error_message": task.error_message,
            "retry_count": task.retry_count,
            "output_files": task.output_files,
            "result": task.result
        }
    
    async def get_dag_status(self, dag_id: str) -> Dict[str, Any]:
        """获取DAG整体状态"""
        total_tasks = len(self.tasks)
        completed_tasks = len(self.completed_nodes)
        failed_tasks = len(self.failed_nodes)
        running_tasks = len([t for t in self.tasks.values() if t.status == TaskStatus.RUNNING])
        
        # 计算总体进度
        progress = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        
        # 获取执行顺序
        execution_order = list(self.tasks.keys())  # 简化处理，实际应该从DAG解析
        
        # 计算总执行时间
        total_execution_time = sum(task.execution_time for task in self.tasks.values())
        
        # 收集所有输出文件
        all_output_files = []
        for task in self.tasks.values():
            all_output_files.extend(task.output_files)
        
        # DAG执行时间
        dag_execution_time = 0
        if self.dag_start_time and self.dag_end_time:
            dag_execution_time = (self.dag_end_time - self.dag_start_time).total_seconds()
        elif self.dag_start_time:
            # 如果任务还在执行中
            dag_execution_time = (datetime.now() - self.dag_start_time).total_seconds()
        
        return {
            "dag_id": dag_id,
            "total_nodes": total_tasks,
            "completed_nodes": completed_tasks,
            "failed_nodes": failed_tasks,
            "running_nodes": running_tasks,
            "progress_percentage": progress,
            "status": "completed" if completed_tasks == total_tasks and total_tasks > 0 else "running" if running_tasks > 0 else "pending",
            "execution_order": execution_order,
            "total_execution_time": total_execution_time,
            "dag_execution_time": dag_execution_time,
            "output_files": all_output_files
        }
    
    async def cancel_dag(self, dag_id: str) -> bool:
        """取消DAG执行"""
        try:
            # 标记所有待执行和正在执行的任务为已取消
            for task in self.tasks.values():
                if task.status in [TaskStatus.PENDING, TaskStatus.RUNNING, TaskStatus.RETRYING]:
                    task.status = TaskStatus.CANCELLED
                    self.cancelled_nodes.add(task.node_id)
            
            logger.info("DAG cancelled", dag_id=dag_id)
            return True
            
        except Exception as e:
            logger.error("Failed to cancel DAG", error=str(e))
            return False
    
    def get_executable_nodes(self, dag_config: DAGConfig) -> List[str]:
        """获取当前可执行的节点"""
        return self.dag_parser.get_executable_nodes(dag_config, self.completed_nodes)
    
    def get_dependency_graph(self, dag_config: DAGConfig) -> Dict[str, List[str]]:
        """获取依赖关系图"""
        graph = {}
        for node in dag_config.nodes:
            node_id = node.node_id
            upstream_ids = node.upstream_task_ids or []
            graph[node_id] = upstream_ids
        return graph
    
    async def cleanup(self):
        """清理资源"""
        self.executor.shutdown(wait=True)
        logger.info("Task scheduler cleanup completed")

# Initialize the global task scheduler instance
task_scheduler = TaskScheduler()