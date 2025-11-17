"""性能优化和内存管理模块"""

import psutil
import pandas as pd
import numpy as np
import structlog
from typing import Any, Dict, List, Optional, Union, Callable
from enum import Enum
from datetime import datetime
import asyncio
import gc
import os
from dataclasses import dataclass
from contextlib import contextmanager
import threading
import time

logger = structlog.get_logger()


class MemoryAlertLevel(Enum):
    """内存警告级别"""
    NORMAL = "normal"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class MemoryStats:
    """内存统计信息"""
    total_memory_mb: float
    available_memory_mb: float
    used_memory_mb: float
    memory_usage_percent: float
    available_memory_percent: float
    alert_level: MemoryAlertLevel
    timestamp: datetime


class MemoryMonitor:
    """内存监控器"""
    
    def __init__(self, warning_threshold: float = 80.0, critical_threshold: float = 95.0):
        self.warning_threshold = warning_threshold
        self.critical_threshold = critical_threshold
        self.monitoring = False
        self.monitor_thread = None
        self.memory_history: List[MemoryStats] = []
        self.alert_callbacks: List[Callable[[MemoryStats], None]] = []
        self.max_history_size = 1000
    
    def start_monitoring(self, interval_seconds: int = 30):
        """开始内存监控"""
        if self.monitoring:
            return
        
        self.monitoring = True
        self.monitor_thread = threading.Thread(
            target=self._monitor_loop,
            args=(interval_seconds,),
            daemon=True
        )
        self.monitor_thread.start()
        
        logger.info("Memory monitoring started", interval_seconds=interval_seconds)
    
    def stop_monitoring(self):
        """停止内存监控"""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        
        logger.info("Memory monitoring stopped")
    
    def _monitor_loop(self, interval_seconds: int):
        """监控循环"""
        while self.monitoring:
            try:
                stats = self.get_memory_stats()
                self._process_memory_stats(stats)
                time.sleep(interval_seconds)
            except Exception as e:
                logger.error("Memory monitoring error", error=str(e))
                time.sleep(interval_seconds)
    
    def get_memory_stats(self) -> MemoryStats:
        """获取当前内存统计"""
        memory = psutil.virtual_memory()
        total_mb = memory.total / (1024 * 1024)
        available_mb = memory.available / (1024 * 1024)
        used_mb = memory.used / (1024 * 1024)
        usage_percent = memory.percent
        available_percent = (available_mb / total_mb) * 100
        
        # 确定警告级别
        if usage_percent >= self.critical_threshold:
            alert_level = MemoryAlertLevel.CRITICAL
        elif usage_percent >= self.warning_threshold:
            alert_level = MemoryAlertLevel.WARNING
        else:
            alert_level = MemoryAlertLevel.NORMAL
        
        return MemoryStats(
            total_memory_mb=total_mb,
            available_memory_mb=available_mb,
            used_memory_mb=used_mb,
            memory_usage_percent=usage_percent,
            available_memory_percent=available_percent,
            alert_level=alert_level,
            timestamp=datetime.now()
        )
    
    def _process_memory_stats(self, stats: MemoryStats):
        """处理内存统计信息"""
        # 添加到历史记录
        self.memory_history.append(stats)
        if len(self.memory_history) > self.max_history_size:
            self.memory_history = self.memory_history[-self.max_history_size:]
        
        # 检查是否需要触发警告
        if stats.alert_level != MemoryAlertLevel.NORMAL:
            logger.warning(
                f"Memory usage {stats.alert_level.value}",
                usage_percent=stats.memory_usage_percent,
                available_mb=stats.available_memory_mb
            )
            
            # 调用警告回调
            for callback in self.alert_callbacks:
                try:
                    callback(stats)
                except Exception as e:
                    logger.error("Memory alert callback error", error=str(e))
    
    def add_alert_callback(self, callback: Callable[[MemoryStats], None]):
        """添加内存警告回调"""
        self.alert_callbacks.append(callback)
    
    def get_memory_history(self, hours: int = 1) -> List[MemoryStats]:
        """获取内存历史记录"""
        cutoff_time = datetime.now().timestamp() - (hours * 3600)
        return [stats for stats in self.memory_history 
                if stats.timestamp.timestamp() > cutoff_time]
    
    def force_garbage_collection(self):
        """强制垃圾回收"""
        collected = gc.collect()
        logger.info("Garbage collection performed", collected_objects=collected)
        return collected


class MemoryOptimizedDataFrame:
    """内存优化的DataFrame包装器"""
    
    def __init__(self, df: pd.DataFrame, name: str = "unnamed"):
        self.df = df.copy()
        self.name = name
        self.original_memory = self.df.memory_usage(deep=True).sum()
        self.optimized = False
        self.optimization_steps = []
    
    def optimize_dtypes(self) -> int:
        """优化数据类型以减少内存使用"""
        if self.optimized:
            return 0
        
        original_memory = self.df.memory_usage(deep=True).sum()
        optimizations = 0
        
        # 优化整数类型
        for col in self.df.select_dtypes(include=['int64']).columns:
            if self.df[col].min() >= 0:  # 非负整数
                if self.df[col].max() <= np.iinfo(np.int8).max:
                    self.df[col] = self.df[col].astype(np.int8)
                    optimizations += 1
                elif self.df[col].max() <= np.iinfo(np.int16).max:
                    self.df[col] = self.df[col].astype(np.int16)
                    optimizations += 1
                elif self.df[col].max() <= np.iinfo(np.int32).max:
                    self.df[col] = self.df[col].astype(np.int32)
                    optimizations += 1
        
        # 优化浮点数类型
        for col in self.df.select_dtypes(include=['float64']).columns:
            if self.df[col].min() >= np.finfo(np.float32).min and \
               self.df[col].max() <= np.finfo(np.float32).max:
                self.df[col] = self.df[col].astype(np.float32)
                optimizations += 1
        
        # 优化对象类型（字符串）
        for col in self.df.select_dtypes(include=['object']).columns:
            if self.df[col].nunique() / len(self.df) < 0.5:  # 如果唯一值少于50%，转换为category
                self.df[col] = self.df[col].astype('category')
                optimizations += 1
        
        new_memory = self.df.memory_usage(deep=True).sum()
        memory_saved = original_memory - new_memory
        
        self.optimization_steps.append({
            "step": "dtype_optimization",
            "optimizations": optimizations,
            "memory_saved": memory_saved,
            "original_mb": original_memory / (1024 * 1024),
            "optimized_mb": new_memory / (1024 * 1024)
        })
        
        self.optimized = True
        
        logger.info(
            "DataFrame dtype optimization completed",
            df_name=self.name,
            optimizations=optimizations,
            memory_saved_mb=memory_saved / (1024 * 1024)
        )
        
        return optimizations
    
    def remove_unused_categories(self) -> int:
        """移除未使用的分类"""
        if not self.optimized:
            return 0
        
        removed_categories = 0
        for col in self.df.select_dtypes(include=['category']).columns:
            original_cats = self.df[col].cat.categories
            self.df[col] = self.df[col].cat.remove_unused_categories()
            new_cats = self.df[col].cat.categories
            if len(new_cats) < len(original_cats):
                removed_categories += len(original_cats) - len(new_cats)
        
        if removed_categories > 0:
            logger.info(
                "Removed unused categories",
                df_name=self.name,
                removed_categories=removed_categories
            )
        
        return removed_categories
    
    def get_memory_usage(self) -> Dict[str, Any]:
        """获取内存使用情况"""
        current_memory = self.df.memory_usage(deep=True).sum()
        return {
            "df_name": self.name,
            "original_memory_mb": self.original_memory / (1024 * 1024),
            "current_memory_mb": current_memory / (1024 * 1024),
            "memory_saved_mb": (self.original_memory - current_memory) / (1024 * 1024),
            "optimization_savings_percent": (
                (self.original_memory - current_memory) / self.original_memory * 100
                if self.original_memory > 0 else 0
            ),
            "optimization_steps": self.optimization_steps,
            "shape": self.df.shape,
            "dtypes": self.df.dtypes.astype(str).to_dict()
        }


class ChunkProcessor:
    """分块处理器"""
    
    def __init__(self, chunk_size: int = 10000):
        self.chunk_size = chunk_size
        self.processed_chunks = 0
        self.total_rows = 0
    
    async def process_file_chunks(
        self,
        file_path: str,
        processor_func: Callable[[pd.DataFrame], pd.DataFrame],
        file_type: str = "csv"
    ) -> List[pd.DataFrame]:
        """分块处理文件"""
        
        results = []
        
        try:
            if file_type.lower() == "csv":
                # 分块读取CSV
                chunk_reader = pd.read_csv(
                    file_path,
                    chunksize=self.chunk_size
                )
                
                for chunk in chunk_reader:
                    self.processed_chunks += 1
                    self.total_rows += len(chunk)
                    
                    # 优化chunk内存
                    optimized_chunk = MemoryOptimizedDataFrame(chunk)
                    optimized_chunk.optimize_dtypes()
                    
                    # 处理chunk
                    processed_chunk = await self._process_chunk(
                        processor_func, 
                        optimized_chunk.df
                    )
                    
                    if processed_chunk is not None and not processed_chunk.empty:
                        results.append(processed_chunk)
                    
                    # 垃圾回收
                    del chunk
                    del optimized_chunk
                    gc.collect()
                
            else:
                # 非分块文件，加载并处理
                if file_type.lower() in ["xlsx", "xls"]:
                    df = pd.read_excel(file_path)
                else:
                    df = pd.read_parquet(file_path)
                
                # 分批处理
                for start_idx in range(0, len(df), self.chunk_size):
                    chunk = df.iloc[start_idx:start_idx + self.chunk_size]
                    
                    self.processed_chunks += 1
                    self.total_rows += len(chunk)
                    
                    # 优化chunk内存
                    optimized_chunk = MemoryOptimizedDataFrame(chunk)
                    optimized_chunk.optimize_dtypes()
                    
                    # 处理chunk
                    processed_chunk = await self._process_chunk(
                        processor_func, 
                        optimized_chunk.df
                    )
                    
                    if processed_chunk is not None and not processed_chunk.empty:
                        results.append(processed_chunk)
                    
                    # 清理内存
                    del chunk
                    del optimized_chunk
                    gc.collect()
        
        except Exception as e:
            logger.error(
                "Chunk processing failed",
                file_path=file_path,
                error=str(e)
            )
            raise
        
        return results
    
    async def _process_chunk(
        self,
        processor_func: Callable[[pd.DataFrame], pd.DataFrame],
        chunk: pd.DataFrame
    ) -> pd.DataFrame:
        """处理单个chunk"""
        try:
            # 异步处理chunk
            loop = asyncio.get_event_loop()
            processed_chunk = await loop.run_in_executor(
                None,
                processor_func,
                chunk
            )
            return processed_chunk
        except Exception as e:
            logger.error("Chunk processing error", error=str(e))
            raise


class ParallelProcessor:
    """并行处理器"""
    
    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers
        self.executor = None
        self.task_results: Dict[str, Any] = {}
    
    async def process_parallel_tasks(
        self,
        tasks: List[Callable],
        task_names: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """并行处理任务"""
        import concurrent.futures
        
        if task_names is None:
            task_names = [f"task_{i}" for i in range(len(tasks))]
        
        results = {}
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_task = {
                executor.submit(task): name 
                for task, name in zip(tasks, task_names)
            }
            
            # 收集结果
            for future in concurrent.futures.as_completed(future_to_task):
                task_name = future_to_task[future]
                try:
                    result = future.result()
                    results[task_name] = result
                except Exception as e:
                    logger.error(
                        "Parallel task failed",
                        task_name=task_name,
                        error=str(e)
                    )
                    results[task_name] = {"error": str(e)}
        
        return results
    
    async def process_dataframe_chunks(
        self,
        df: pd.DataFrame,
        chunk_processor: Callable[[pd.DataFrame, int], pd.DataFrame],
        n_chunks: Optional[int] = None
    ) -> List[pd.DataFrame]:
        """并行处理DataFrame chunks"""
        
        if n_chunks is None:
            n_chunks = min(self.max_workers, len(df) // 1000 + 1)
        
        # 分割DataFrame
        chunk_size = len(df) // n_chunks
        chunks = []
        for i in range(n_chunks):
            start = i * chunk_size
            if i == n_chunks - 1:
                end = len(df)
            else:
                end = (i + 1) * chunk_size
            chunks.append((df.iloc[start:end], i))
        
        # 创建处理任务
        tasks = [lambda c=chunk, idx=idx: chunk_processor(c, idx) for chunk, idx in chunks]
        task_names = [f"chunk_{i}" for i in range(len(chunks))]
        
        # 并行处理
        results = await self.process_parallel_tasks(tasks, task_names)
        
        # 提取结果
        processed_chunks = []
        for task_name in task_names:
            if task_name in results and "error" not in results[task_name]:
                processed_chunks.append(results[task_name])
        
        return processed_chunks


class LazyDataLoader:
    """懒加载数据加载器"""
    
    def __init__(self, file_path: str, file_type: str = "csv"):
        self.file_path = file_path
        self.file_type = file_type
        self._df_cache = None
        self._metadata_cache = None
        self._loaded = False
    
    @property
    def metadata(self) -> Dict[str, Any]:
        """获取文件元数据（不加载数据）"""
        if self._metadata_cache is None:
            self._metadata_cache = self._load_metadata()
        return self._metadata_cache
    
    @property
    def dataframe(self) -> pd.DataFrame:
        """获取DataFrame（懒加载）"""
        if not self._loaded:
            self._df_cache = self._load_dataframe()
            self._loaded = True
        return self._df_cache
    
    def _load_metadata(self) -> Dict[str, Any]:
        """加载文件元数据"""
        if self.file_type.lower() == "csv":
            # 只读取头部获取元数据
            df_sample = pd.read_csv(self.file_path, nrows=0)
            return {
                "columns": list(df_sample.columns),
                "dtypes": df_sample.dtypes.astype(str).to_dict(),
                "file_size": os.path.getsize(self.file_path),
                "estimated_rows": self._estimate_csv_rows()
            }
        elif self.file_type.lower() in ["xlsx", "xls"]:
            df_sample = pd.read_excel(self.file_path, nrows=0)
            return {
                "columns": list(df_sample.columns),
                "dtypes": df_sample.dtypes.astype(str).to_dict(),
                "file_size": os.path.getsize(self.file_path)
            }
        else:
            return {"error": f"Unsupported file type: {self.file_type}"}
    
    def _estimate_csv_rows(self) -> int:
        """估算CSV文件行数"""
        try:
            with open(self.file_path, 'r') as f:
                # 读取第一行获取分隔符
                first_line = f.readline()
                separator = ',' if ',' in first_line else ';'
                
                # 估算总行数
                total_lines = sum(1 for _ in f)
                return total_lines
        except:
            return 0
    
    def _load_dataframe(self) -> pd.DataFrame:
        """加载DataFrame"""
        if self.file_type.lower() == "csv":
            return pd.read_csv(self.file_path)
        elif self.file_type.lower() in ["xlsx", "xls"]:
            return pd.read_excel(self.file_path)
        elif self.file_type.lower() == "parquet":
            return pd.read_parquet(self.file_path)
        else:
            raise ValueError(f"Unsupported file type: {self.file_type}")
    
    def preload(self):
        """预加载数据"""
        if not self._loaded:
            _ = self.dataframe
    
    def unload(self):
        """卸载数据以释放内存"""
        self._df_cache = None
        self._loaded = False
        gc.collect()


class PerformanceOptimizer:
    """性能优化器"""
    
    def __init__(self):
        self.memory_monitor = MemoryMonitor()
        self.optimization_strategies = {
            "memory": self._optimize_memory,
            "io": self._optimize_io,
            "computation": self._optimize_computation
        }
        self.enabled_optimizations = set()
    
    def enable_optimization(self, strategy: str):
        """启用优化策略"""
        if strategy in self.optimization_strategies:
            self.enabled_optimizations.add(strategy)
            logger.info(f"Optimization strategy enabled: {strategy}")
        else:
            logger.warning(f"Unknown optimization strategy: {strategy}")
    
    def disable_optimization(self, strategy: str):
        """禁用优化策略"""
        if strategy in self.enabled_optimizations:
            self.enabled_optimizations.remove(strategy)
            logger.info(f"Optimization strategy disabled: {strategy}")
    
    def apply_optimizations(self, data: Any) -> Any:
        """应用启用的优化策略"""
        optimized_data = data
        
        for strategy in self.enabled_optimizations:
            if strategy in self.optimization_strategies:
                try:
                    optimized_data = self.optimization_strategies[strategy](optimized_data)
                except Exception as e:
                    logger.error(f"Optimization failed for strategy {strategy}", error=str(e))
        
        return optimized_data
    
    def _optimize_memory(self, data: Any) -> Any:
        """内存优化"""
        if isinstance(data, pd.DataFrame):
            optimized_df = MemoryOptimizedDataFrame(data)
            optimized_df.optimize_dtypes()
            optimized_df.remove_unused_categories()
            return optimized_df.df
        return data
    
    def _optimize_io(self, data: Any) -> Any:
        """IO优化"""
        if isinstance(data, pd.DataFrame):
            # 使用更高效的序列化格式
            if hasattr(data, 'to_parquet'):
                return data  # Parquet格式已经在内部优化
        return data
    
    def _optimize_computation(self, data: Any) -> Any:
        """计算优化"""
        if isinstance(data, pd.DataFrame):
            # 使用向量化操作
            return data
        return data
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """获取性能统计"""
        return {
            "memory_stats": self.memory_monitor.get_memory_stats().__dict__,
            "enabled_optimizations": list(self.enabled_optimizations),
            "optimization_strategies": list(self.optimization_strategies.keys())
        }


# 全局性能优化器实例
performance_optimizer = PerformanceOptimizer()

# 预启用一些优化策略
performance_optimizer.enable_optimization("memory")


@contextmanager
def memory_optimized_context(operation_name: str):
    """内存优化上下文管理器"""
    # 进入时的内存检查
    initial_stats = performance_optimizer.memory_monitor.get_memory_stats()
    
    try:
        yield
    finally:
        # 退出时的内存检查和清理
        final_stats = performance_optimizer.memory_monitor.get_memory_stats()
        
        if final_stats.alert_level != MemoryAlertLevel.NORMAL:
            logger.warning(
                f"High memory usage after {operation_name}",
                initial_mb=initial_stats.used_memory_mb,
                final_mb=final_stats.used_memory_mb,
                alert_level=final_stats.alert_level.value
            )
            
            # 强制垃圾回收
            performance_optimizer.memory_monitor.force_garbage_collection()


def monitor_memory_usage(func: Callable) -> Callable:
    """内存使用监控装饰器"""
    def wrapper(*args, **kwargs):
        initial_stats = performance_optimizer.memory_monitor.get_memory_stats()
        
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            final_stats = performance_optimizer.memory_monitor.get_memory_stats()
            
            memory_diff = final_stats.used_memory_mb - initial_stats.used_memory_mb
            
            if abs(memory_diff) > 100:  # 如果内存变化超过100MB
                logger.info(
                    f"Memory usage changed significantly in {func.__name__}",
                    initial_mb=initial_stats.used_memory_mb,
                    final_mb=final_stats.used_memory_mb,
                    change_mb=memory_diff
                )
    return wrapper