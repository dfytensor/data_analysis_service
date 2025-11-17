"""数据模型和Pydantic schemas"""

from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class TaskStatus(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRYING = "retrying"


class OperatorType(str, Enum):
    """操作器类型枚举"""
    DATA_INPUT = "data_input"
    DATA_OUTPUT = "data_output"
    DATA_CLEANING = "data_cleaning"
    DATA_TRANSFORMATION = "data_transformation"
    DATA_ANALYSIS = "data_analysis"
    DATA_MERGING = "data_merging"
    TIME_SERIES = "time_series"
    ADVANCED_ANALYSIS = "advanced_analysis"


# 基础节点配置模型
class NodeConfig(BaseModel):
    """节点配置模型"""
    node_id: str = Field(..., description="节点唯一标识符")
    operator_type: OperatorType = Field(..., description="操作器类型")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="操作参数")
    upstream_task_ids: List[str] = Field(default_factory=list, description="上游节点ID列表")
    output_schema: Optional[Dict[str, Any]] = Field(default=None, description="输出数据模式")
    error_handling: Optional[Dict[str, Any]] = Field(default=None, description="错误处理配置")


# DAG配置模型
class DAGConfig(BaseModel):
    """DAG配置模型"""
    dag_id: str = Field(..., description="DAG唯一标识符")
    version: str = Field(default="1.0", description="DAG版本")
    description: str = Field(default="", description="DAG描述")
    global_parameters: Dict[str, Any] = Field(default_factory=dict, description="全局参数")
    nodes: List[NodeConfig] = Field(..., description="节点列表")
    outputs: Optional[List[Dict[str, Any]]] = Field(default=None, description="输出配置")


# 任务相关模型
class TaskRequest(BaseModel):
    """任务提交请求模型"""
    dag_config: DAGConfig = Field(..., description="DAG配置")
    priority: int = Field(default=1, description="任务优先级（1-10，10为最高）")
    timeout: Optional[int] = Field(default=None, description="任务超时时间（秒）")


class TaskResponse(BaseModel):
    """任务提交响应模型"""
    task_id: str = Field(..., description="任务ID")
    dag_id: str = Field(..., description="DAG ID")
    status: TaskStatus = Field(..., description="任务状态")
    message: str = Field(..., description="响应消息")
    submitted_at: datetime = Field(..., description="提交时间")


class TaskStatusResponse(BaseModel):
    """任务状态响应模型"""
    task_id: str = Field(..., description="任务ID")
    dag_id: str = Field(..., description="DAG ID")
    status: TaskStatus = Field(..., description="当前状态")
    progress_percentage: float = Field(..., description="进度百分比")
    started_at: Optional[datetime] = Field(default=None, description="开始时间")
    completed_at: Optional[datetime] = Field(default=None, description="完成时间")
    error_message: Optional[str] = Field(default=None, description="错误信息")
    node_statuses: List[Dict[str, Any]] = Field(default_factory=list, description="节点状态列表")


class DAGStatusResponse(BaseModel):
    """DAG状态响应模型"""
    dag_id: str = Field(..., description="DAG ID")
    total_nodes: int = Field(..., description="总节点数")
    completed_nodes: int = Field(..., description="已完成节点数")
    failed_nodes: int = Field(..., description="失败节点数")
    running_nodes: int = Field(..., description="运行中节点数")
    progress_percentage: float = Field(..., description="总体进度")
    status: TaskStatus = Field(..., description="整体状态")
    execution_order: List[str] = Field(default_factory=list, description="执行顺序")


# 文件相关模型
class FileUploadResponse(BaseModel):
    """文件上传响应模型"""
    file_id: str = Field(..., description="文件ID")
    filename: str = Field(..., description="文件名")
    file_path: str = Field(..., description="文件路径")
    file_size: int = Field(..., description="文件大小（字节）")
    upload_time: datetime = Field(..., description="上传时间")
    file_type: str = Field(..., description="文件类型")


class FileListResponse(BaseModel):
    """文件列表响应模型"""
    files: List[FileUploadResponse] = Field(..., description="文件列表")
    total_files: int = Field(..., description="文件总数")
    total_size: int = Field(..., description="总大小")


# 结果相关模型
class ExecutionResult(BaseModel):
    """执行结果模型"""
    node_id: str = Field(..., description="节点ID")
    status: str = Field(..., description="执行状态")
    result_path: Optional[str] = Field(default=None, description="结果文件路径")
    result_info: Optional[Dict[str, Any]] = Field(default=None, description="结果信息")
    execution_time: float = Field(..., description="执行时间（秒）")
    memory_usage: int = Field(..., description="内存使用量（字节）")


class TaskResults(BaseModel):
    """任务结果模型"""
    task_id: str = Field(..., description="任务ID")
    dag_id: str = Field(..., description="DAG ID")
    status: TaskStatus = Field(..., description="任务状态")
    started_at: datetime = Field(..., description="开始时间")
    completed_at: Optional[datetime] = Field(default=None, description="完成时间")
    total_execution_time: float = Field(..., description="总执行时间")
    node_results: List[ExecutionResult] = Field(..., description="节点执行结果")
    output_files: List[str] = Field(default_factory=list, description="输出文件列表")
    summary: Dict[str, Any] = Field(default_factory=dict, description="执行摘要")


# 监控和统计模型
class SystemStats(BaseModel):
    """系统统计模型"""
    active_tasks: int = Field(..., description="活跃任务数")
    completed_tasks: int = Field(..., description="已完成任务数")
    failed_tasks: int = Field(..., description="失败任务数")
    total_files: int = Field(..., description="总文件数")
    total_memory_usage: int = Field(..., description="总内存使用量")
    uptime: int = Field(..., description="运行时间（秒）")


class NodeInfo(BaseModel):
    """节点信息模型"""
    node_id: str = Field(..., description="节点ID")
    operator_type: str = Field(..., description="操作器类型")
    status: str = Field(..., description="节点状态")
    progress: float = Field(..., description="节点进度")
    current_step: str = Field(..., description="当前步骤")
    estimated_completion: Optional[datetime] = Field(default=None, description="预计完成时间")


# 错误响应模型
class ErrorResponse(BaseModel):
    """错误响应模型"""
    error: str = Field(..., description="错误类型")
    message: str = Field(..., description="错误消息")
    details: Optional[Dict[str, Any]] = Field(default=None, description="错误详情")
    timestamp: datetime = Field(..., description="错误时间")
    request_id: Optional[str] = Field(default=None, description="请求ID")


# 监控消息模型（WebSocket用）
class TaskUpdate(BaseModel):
    """任务更新消息"""
    task_id: str = Field(..., description="任务ID")
    status: TaskStatus = Field(..., description="任务状态")
    progress: float = Field(..., description="进度")
    message: str = Field(..., description="更新消息")
    timestamp: datetime = Field(..., description="时间戳")


class NodeUpdate(BaseModel):
    """节点更新消息"""
    task_id: str = Field(..., description="任务ID")
    node_id: str = Field(..., description="节点ID")
    status: str = Field(..., description="节点状态")
    progress: float = Field(..., description="节点进度")
    current_operation: str = Field(..., description="当前操作")
    timestamp: datetime = Field(..., description="时间戳")


# 配置和模板模型
class OperatorTemplate(BaseModel):
    """操作器模板模型"""
    operator_type: str = Field(..., description="操作器类型")
    template_name: str = Field(..., description="模板名称")
    description: str = Field(..., description="模板描述")
    parameters: Dict[str, Any] = Field(..., description="参数模板")
    example_config: Dict[str, Any] = Field(..., description="示例配置")


class ValidationError(BaseModel):
    """验证错误模型"""
    field: str = Field(..., description="字段名")
    message: str = Field(..., description="错误消息")
    value: Any = Field(..., description="错误值")


class ConfigValidationResponse(BaseModel):
    """配置验证响应模型"""
    valid: bool = Field(..., description="是否有效")
    errors: List[ValidationError] = Field(default_factory=list, description="验证错误")
    warnings: List[str] = Field(default_factory=list, description="警告信息")
    suggestions: List[str] = Field(default_factory=list, description="建议信息")