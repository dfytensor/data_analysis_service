"""错误处理和异常管理模块"""

from typing import Any, Dict, List, Optional, Callable, Union
from enum import Enum
from datetime import datetime
import structlog
import traceback
import asyncio
from dataclasses import dataclass, field
from contextlib import contextmanager

logger = structlog.get_logger()


class ErrorLevel(Enum):
    """错误级别"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """错误类别"""
    VALIDATION = "validation"  # 验证错误
    DATA_PROCESSING = "data_processing"  # 数据处理错误
    FILE_IO = "file_io"  # 文件IO错误
    NETWORK = "network"  # 网络错误
    SYSTEM = "system"  # 系统错误
    RESOURCE = "resource"  # 资源错误


@dataclass
class ErrorInfo:
    """错误信息"""
    error_id: str
    level: ErrorLevel
    category: ErrorCategory
    message: str
    details: Dict[str, Any]
    context: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    stack_trace: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 0


class ErrorHandler:
    """错误处理器"""
    
    def __init__(self):
        self.error_registry: Dict[str, ErrorInfo] = {}
        self.retry_handlers: Dict[str, Callable] = {}
        self.notification_handlers: List[Callable] = []
    
    def register_error(
        self,
        error_id: str,
        level: ErrorLevel,
        category: ErrorCategory,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        context: Optional[Dict[str, Any]] = None,
        max_retries: int = 0
    ) -> ErrorInfo:
        """注册错误"""
        
        error_info = ErrorInfo(
            error_id=error_id,
            level=level,
            category=category,
            message=message,
            details=details or {},
            context=context or {},
            stack_trace=traceback.format_exc() if details and "exception" in details else None,
            max_retries=max_retries
        )
        
        self.error_registry[error_id] = error_info
        
        # 记录日志
        log_data = {
            "error_id": error_id,
            "level": level.value,
            "category": category.value,
            "message": message,
            "details": details,
            "context": context
        }
        
        if level == ErrorLevel.CRITICAL:
            logger.critical("Critical error occurred", **log_data)
        elif level == ErrorLevel.ERROR:
            logger.error("Error occurred", **log_data)
        elif level == ErrorLevel.WARNING:
            logger.warning("Warning occurred", **log_data)
        else:
            logger.info("Info message", **log_data)
        
        return error_info
    
    def register_retry_handler(self, error_category: str, handler: Callable):
        """注册重试处理器"""
        self.retry_handlers[error_category] = handler
    
    def register_notification_handler(self, handler: Callable):
        """注册通知处理器"""
        self.notification_handlers.append(handler)
    
    def get_error(self, error_id: str) -> Optional[ErrorInfo]:
        """获取错误信息"""
        return self.error_registry.get(error_id)
    
    def get_errors_by_category(self, category: ErrorCategory) -> List[ErrorInfo]:
        """按类别获取错误"""
        return [error for error in self.error_registry.values() 
                if error.category == category]
    
    def get_errors_by_level(self, level: ErrorLevel) -> List[ErrorInfo]:
        """按级别获取错误"""
        return [error for error in self.error_registry.values() 
                if error.level == level]
    
    def clear_errors(self, older_than_hours: int = 24):
        """清理旧错误"""
        current_time = datetime.now()
        to_remove = []
        
        for error_id, error_info in self.error_registry.items():
            age_hours = (current_time - error_info.timestamp).total_seconds() / 3600
            if age_hours > older_than_hours:
                to_remove.append(error_id)
        
        for error_id in to_remove:
            del self.error_registry[error_id]
        
        logger.info("Cleaned up old errors", count=len(to_remove))


class RetryStrategy:
    """重试策略"""
    
    def __init__(self, max_retries: int = 3, backoff_factor: float = 2.0, max_delay: float = 60.0):
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.max_delay = max_delay
    
    def calculate_delay(self, retry_count: int) -> float:
        """计算重试延迟"""
        delay = min(self.backoff_factor ** retry_count, self.max_delay)
        # 添加随机抖动，避免同时重试
        import random
        jitter = random.uniform(0.1, 0.3) * delay
        return delay + jitter
    
    def should_retry(self, retry_count: int, exception: Exception) -> bool:
        """判断是否应该重试"""
        if retry_count >= self.max_retries:
            return False
        
        # 根据异常类型决定是否重试
        if isinstance(exception, (FileNotFoundError, PermissionError)):
            return False  # 这些错误不会通过重试解决
        
        if isinstance(exception, (TimeoutError, ConnectionError)):
            return True  # 这些错误可能通过重试解决
        
        return True  # 默认重试


class CircuitBreaker:
    """熔断器"""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    def call(self, func: Callable, *args, **kwargs) -> Any:
        """执行函数调用"""
        if self.state == "OPEN":
            if self._should_attempt_reset():
                self.state = "HALF_OPEN"
            else:
                raise Exception("Circuit breaker is OPEN")
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise e
    
    def _on_success(self):
        """成功回调"""
        self.failure_count = 0
        self.state = "CLOSED"
    
    def _on_failure(self):
        """失败回调"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
    
    def _should_attempt_reset(self) -> bool:
        """判断是否应该尝试重置"""
        if self.last_failure_time is None:
            return True
        
        elapsed = (datetime.now() - self.last_failure_time).total_seconds()
        return elapsed >= self.recovery_timeout


class CheckpointManager:
    """检查点管理器"""
    
    def __init__(self, checkpoint_dir: str = "checkpoints"):
        self.checkpoint_dir = checkpoint_dir
        self.active_checkpoints: Dict[str, Dict[str, Any]] = {}
        
        import os
        os.makedirs(checkpoint_dir, exist_ok=True)
    
    def create_checkpoint(
        self,
        checkpoint_id: str,
        dag_config: Dict[str, Any],
        completed_nodes: List[str],
        node_results: Dict[str, Any]
    ):
        """创建检查点"""
        checkpoint_data = {
            "dag_config": dag_config,
            "completed_nodes": completed_nodes,
            "node_results": node_results,
            "created_at": datetime.now().isoformat(),
            "version": "1.0"
        }
        
        self.active_checkpoints[checkpoint_id] = checkpoint_data
        
        # 持久化到文件
        checkpoint_file = f"{self.checkpoint_dir}/{checkpoint_id}.json"
        import json
        with open(checkpoint_file, 'w') as f:
            json.dump(checkpoint_data, f, indent=2)
        
        logger.info("Checkpoint created", checkpoint_id=checkpoint_id)
    
    def load_checkpoint(self, checkpoint_id: str) -> Optional[Dict[str, Any]]:
        """加载检查点"""
        # 首先检查内存中的检查点
        if checkpoint_id in self.active_checkpoints:
            return self.active_checkpoints[checkpoint_id]
        
        # 从文件加载
        checkpoint_file = f"{self.checkpoint_dir}/{checkpoint_id}.json"
        if os.path.exists(checkpoint_file):
            import json
            with open(checkpoint_file, 'r') as f:
                checkpoint_data = json.load(f)
            
            self.active_checkpoints[checkpoint_id] = checkpoint_data
            return checkpoint_data
        
        return None
    
    def update_checkpoint(
        self,
        checkpoint_id: str,
        new_completed_nodes: List[str],
        new_node_results: Dict[str, Any]
    ):
        """更新检查点"""
        if checkpoint_id in self.active_checkpoints:
            checkpoint = self.active_checkpoints[checkpoint_id]
            checkpoint["completed_nodes"] = new_completed_nodes
            checkpoint["node_results"] = new_node_results
            checkpoint["updated_at"] = datetime.now().isoformat()
            
            # 重新持久化
            self._persist_checkpoint(checkpoint_id, checkpoint)
            
            logger.info("Checkpoint updated", checkpoint_id=checkpoint_id)
    
    def delete_checkpoint(self, checkpoint_id: str):
        """删除检查点"""
        if checkpoint_id in self.active_checkpoints:
            del self.active_checkpoints[checkpoint_id]
        
        # 删除文件
        checkpoint_file = f"{self.checkpoint_dir}/{checkpoint_id}.json"
        if os.path.exists(checkpoint_file):
            os.remove(checkpoint_file)
        
        logger.info("Checkpoint deleted", checkpoint_id=checkpoint_id)
    
    def _persist_checkpoint(self, checkpoint_id: str, checkpoint_data: Dict[str, Any]):
        """持久化检查点到文件"""
        checkpoint_file = f"{self.checkpoint_dir}/{checkpoint_id}.json"
        import json
        with open(checkpoint_file, 'w') as f:
            json.dump(checkpoint_data, f, indent=2)
    
    def list_checkpoints(self) -> List[str]:
        """列出所有检查点"""
        return list(self.active_checkpoints.keys())


class FaultTolerantExecutor:
    """容错执行器"""
    
    def __init__(self, error_handler: ErrorHandler, retry_strategy: RetryStrategy):
        self.error_handler = error_handler
        self.retry_strategy = retry_strategy
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
    
    def execute_with_fault_tolerance(
        self,
        operation_name: str,
        func: Callable,
        *args,
        error_category: ErrorCategory = ErrorCategory.SYSTEM,
        enable_circuit_breaker: bool = True,
        fallback_func: Optional[Callable] = None,
        **kwargs
    ) -> Any:
        """带容错机制的执行"""
        
        # 获取或创建熔断器
        if enable_circuit_breaker:
            if operation_name not in self.circuit_breakers:
                self.circuit_breakers[operation_name] = CircuitBreaker()
            circuit_breaker = self.circuit_breakers[operation_name]
        else:
            circuit_breaker = None
        
        retry_count = 0
        last_exception = None
        
        while retry_count <= self.retry_strategy.max_retries:
            try:
                if circuit_breaker:
                    return circuit_breaker.call(func, *args, **kwargs)
                else:
                    return func(*args, **kwargs)
                    
            except Exception as e:
                last_exception = e
                retry_count += 1
                
                # 注册错误
                error_id = f"{operation_name}_{retry_count}"
                error_handler.register_error(
                    error_id=error_id,
                    level=ErrorLevel.ERROR,
                    category=error_category,
                    message=f"Operation {operation_name} failed",
                    details={
                        "exception": str(e),
                        "exception_type": type(e).__name__,
                        "retry_count": retry_count,
                        "args": str(args),
                        "kwargs": str(kwargs)
                    },
                    context={
                        "operation_name": operation_name,
                        "max_retries": self.retry_strategy.max_retries
                    },
                    max_retries=self.retry_strategy.max_retries
                )
                
                # 检查是否应该重试
                if not self.retry_strategy.should_retry(retry_count, e):
                    break
                
                # 计算延迟并等待
                if retry_count <= self.retry_strategy.max_retries:
                    delay = self.retry_strategy.calculate_delay(retry_count)
                    logger.warning(
                        f"Operation {operation_name} failed, retrying in {delay:.2f}s",
                        retry_count=retry_count,
                        max_retries=self.retry_strategy.max_retries,
                        error=str(e)
                    )
                    asyncio.sleep(delay)
        
        # 所有重试都失败了，尝试使用备选方案
        if fallback_func:
            try:
                logger.info(f"Using fallback for operation {operation_name}")
                return fallback_func(*args, **kwargs)
            except Exception as fallback_error:
                logger.error(f"Fallback also failed for operation {operation_name}", error=str(fallback_error))
        
        # 最终失败
        error_id = f"{operation_name}_final_failure"
        error_handler.register_error(
            error_id=error_id,
            level=ErrorLevel.CRITICAL,
            category=error_category,
            message=f"Operation {operation_name} failed after all retries",
            details={
                "final_exception": str(last_exception),
                "final_exception_type": type(last_exception).__name__ if last_exception else None,
                "total_retries": retry_count,
                "fallback_used": fallback_func is not None
            },
            context={"operation_name": operation_name},
            max_retries=0
        )
        
        raise last_exception
    
    @contextmanager
    def error_context(
        self,
        operation_name: str,
        context_data: Optional[Dict[str, Any]] = None,
        error_category: ErrorCategory = ErrorCategory.SYSTEM
    ):
        """错误上下文管理器"""
        try:
            logger.info(f"Starting operation: {operation_name}", context=context_data)
            yield
        except Exception as e:
            error_id = f"{operation_name}_context_error"
            self.error_handler.register_error(
                error_id=error_id,
                level=ErrorLevel.ERROR,
                category=error_category,
                message=f"Error in operation context: {operation_name}",
                details={
                    "exception": str(e),
                    "exception_type": type(e).__name__,
                    "context_data": context_data
                },
                context={"operation_name": operation_name}
            )
            logger.error(f"Operation context failed: {operation_name}", error=str(e))
            raise
        finally:
            logger.info(f"Completed operation: {operation_name}")


# 全局错误处理器实例
error_handler = ErrorHandler()
retry_strategy = RetryStrategy()
checkpoint_manager = CheckpointManager()
fault_tolerant_executor = FaultTolerantExecutor(error_handler, retry_strategy)


# 预定义的错误处理函数
def handle_file_error(func: Callable) -> Callable:
    """文件错误处理装饰器"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except FileNotFoundError as e:
            error_handler.register_error(
                error_id=f"file_not_found_{id(e)}",
                level=ErrorLevel.ERROR,
                category=ErrorCategory.FILE_IO,
                message=f"File not found: {e.filename}",
                details={"filename": e.filename}
            )
            raise
        except PermissionError as e:
            error_handler.register_error(
                error_id=f"permission_denied_{id(e)}",
                level=ErrorLevel.ERROR,
                category=ErrorCategory.FILE_IO,
                message=f"Permission denied: {e.filename}",
                details={"filename": e.filename}
            )
            raise
    return wrapper


def handle_data_error(func: Callable) -> Callable:
    """数据错误处理装饰器"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            error_handler.register_error(
                error_id=f"data_value_error_{id(e)}",
                level=ErrorLevel.ERROR,
                category=ErrorCategory.DATA_PROCESSING,
                message=f"Data value error: {str(e)}",
                details={"exception": str(e)}
            )
            raise
        except KeyError as e:
            error_handler.register_error(
                error_id=f"data_key_error_{id(e)}",
                level=ErrorLevel.ERROR,
                category=ErrorCategory.DATA_PROCESSING,
                message=f"Data key error: {str(e)}",
                details={"missing_key": str(e)}
            )
            raise
    return wrapper


def handle_validation_error(func: Callable) -> Callable:
    """验证错误处理装饰器"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            error_handler.register_error(
                error_id=f"validation_error_{id(e)}",
                level=ErrorLevel.WARNING,
                category=ErrorCategory.VALIDATION,
                message=f"Validation error: {str(e)}",
                details={"exception": str(e)}
            )
            raise
    return wrapper