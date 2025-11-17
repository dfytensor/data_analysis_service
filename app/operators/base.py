"""基础操作器抽象类"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Union
import pandas as pd
import structlog
import asyncio
from contextlib import contextmanager

logger = structlog.get_logger()


class BaseOperator(ABC):
    """基础操作器抽象类"""
    
    def __init__(self):
        self.supported_subtypes = []
    
    @abstractmethod
    async def execute(
        self,
        parameters: Dict[str, Any],
        data: Optional[pd.DataFrame] = None,
        all_data: Optional[Dict[str, pd.DataFrame]] = None,
        context: Optional[Any] = None
    ) -> Optional[pd.DataFrame]:
        """执行操作"""
        pass
    
    async def execute_subtype(
        self,
        subtype: str,
        parameters: Dict[str, Any],
        data: Optional[pd.DataFrame] = None,
        all_data: Optional[Dict[str, pd.DataFrame]] = None,
        context: Optional[Any] = None
    ) -> Optional[pd.DataFrame]:
        """按子类型执行操作"""
        if subtype not in self.supported_subtypes:
            raise ValueError(f"Unsupported subtype: {subtype}")
        
        # 根据子类型分发到不同的处理方法
        method_name = f"_execute_{subtype}"
        if hasattr(self, method_name):
            method = getattr(self, method_name)
            return await method(parameters, data, all_data, context)
        else:
            raise NotImplementedError(f"Subtype {subtype} not implemented")
    
    def validate_parameters(self, parameters: Dict[str, Any], required_params: List[str]) -> bool:
        """验证参数"""
        for param in required_params:
            if param not in parameters:
                logger.error("Missing required parameter", parameter=param)
                return False
        return True
    
    def validate_data(self, data: Optional[pd.DataFrame]) -> bool:
        """验证数据"""
        if data is None:
            logger.warning("No data provided to operator")
            return False
        
        if data.empty:
            logger.warning("Empty DataFrame provided to operator")
            return False
        
        return True
    
    @contextmanager
    def memory_monitor(self, operation_name: str):
        """内存监控上下文"""
        import psutil
        import gc
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        try:
            yield
        finally:
            current_memory = process.memory_info().rss / 1024 / 1024  # MB
            memory_increase = current_memory - initial_memory
            
            logger.info(
                f"Memory usage after {operation_name}",
                initial_mb=initial_memory,
                current_mb=current_memory,
                increase_mb=memory_increase
            )
            
            # 如果内存增长过多，触发垃圾回收
            if memory_increase > 100:  # 100MB阈值
                logger.info("Triggering garbage collection")
                gc.collect()
    
    def log_operation_start(self, operation: str, data_shape: Optional[tuple] = None):
        """记录操作开始"""
        logger.info(
            f"Starting {operation}",
            data_shape=data_shape
        )
    
    def log_operation_complete(self, operation: str, result_shape: Optional[tuple] = None):
        """记录操作完成"""
        logger.info(
            f"Completed {operation}",
            result_shape=result_shape
        )
    
    def create_sample_data(self, n_rows: int = 100) -> pd.DataFrame:
        """创建示例数据"""
        import numpy as np
        import random
        from datetime import datetime, timedelta
        
        # 生成示例数据
        data = {
            'id': range(1, n_rows + 1),
            'name': [f'Name_{i}' for i in range(1, n_rows + 1)],
            'age': np.random.randint(18, 80, n_rows),
            'salary': np.random.normal(50000, 15000, n_rows).round(2),
            'department': np.random.choice(['Sales', 'Marketing', 'IT', 'HR'], n_rows),
            'hire_date': [
                datetime.now() - timedelta(days=random.randint(1, 3650))
                for _ in range(n_rows)
            ]
        }
        
        df = pd.DataFrame(data)
        return df
    
    def add_missing_values(self, df: pd.DataFrame, missing_rate: float = 0.1) -> pd.DataFrame:
        """向DataFrame添加缺失值"""
        df_with_missing = df.copy()
        n_total = df.size
        n_missing = int(n_total * missing_rate)
        
        # 随机选择要设置为NaN的位置
        indices = [(i, j) for i in range(df.shape[0]) for j in range(df.shape[1])]
        random.shuffle(indices)
        
        for i, j in indices[:n_missing]:
            df_with_missing.iloc[i, j] = np.nan
        
        return df_with_missing
    
    def get_data_info(self, df: pd.DataFrame) -> Dict[str, Any]:
        """获取数据信息"""
        return {
            'shape': df.shape,
            'columns': list(df.columns),
            'dtypes': df.dtypes.to_dict(),
            'memory_usage': df.memory_usage(deep=True).sum(),
            'null_counts': df.isnull().sum().to_dict(),
            'duplicate_rows': df.duplicated().sum()
        }