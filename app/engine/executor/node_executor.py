"""节点执行引擎 - 执行具体的Pandas操作"""

from typing import Any, Dict, List, Optional, Union
import pandas as pd
import numpy as np
from pathlib import Path
import structlog
from abc import ABC, abstractmethod
from contextlib import contextmanager
import asyncio
from datetime import datetime
import os

from app.operators.base import BaseOperator

logger = structlog.get_logger()


class ExecutionContext:
    """执行上下文 - 存储中间结果和数据传递"""
    
    def __init__(self):
        self.data_store: Dict[str, pd.DataFrame] = {}
        self.metadata: Dict[str, Any] = {}
        self.variable_store: Dict[str, Any] = {}
    
    def set_data(self, key: str, data: pd.DataFrame):
        """设置数据"""
        self.data_store[key] = data
        logger.debug("Data stored in context", key=key, shape=data.shape)
    
    def get_data(self, key: str) -> Optional[pd.DataFrame]:
        """获取数据"""
        return self.data_store.get(key)
    
    def set_metadata(self, key: str, value: Any):
        """设置元数据"""
        self.metadata[key] = value
    
    def get_metadata(self, key: str, default=None) -> Any:
        """获取元数据"""
        return self.metadata.get(key, default)
    
    def set_variable(self, key: str, value: Any):
        """设置变量"""
        self.variable_store[key] = value
    
    def get_variable(self, key: str, default=None) -> Any:
        """获取变量"""
        return self.variable_store.get(key, default)
    
    def get_all_data(self) -> Dict[str, pd.DataFrame]:
        """获取所有数据"""
        return self.data_store.copy()
    
    def clear(self):
        """清空上下文"""
        self.data_store.clear()
        self.metadata.clear()
        self.variable_store.clear()


class NodeExecutor:
    """节点执行引擎"""
    
    def __init__(self):
        self.operators = self._initialize_operators()
        self.context = ExecutionContext()
    
    def _initialize_operators(self) -> Dict[str, BaseOperator]:
        """初始化操作器"""
        from app.operators import (
            DataInputOperator, DataOutputOperator, DataCleaningOperator,
            DataTransformationOperator, DataAnalysisOperator, DataMergingOperator
        )
        
        return {
            "data_input": DataInputOperator(),
            "data_output": DataOutputOperator(),
            "data_cleaning": DataCleaningOperator(),
            "data_transformation": DataTransformationOperator(),
            "data_analysis": DataAnalysisOperator(),
            "data_merging": DataMergingOperator(),
            # 可以添加更多操作器
        }
    
    async def execute_node(
        self, 
        node_config: Dict[str, Any], 
        context: Optional[ExecutionContext] = None
    ) -> Dict[str, Any]:
        """执行单个节点"""
        
        if context is None:
            context = self.context
        
        node_id = node_config['node_id']
        operator_type = node_config['operator_type']
        parameters = node_config.get('parameters', {})
        
        start_time = datetime.now()
        logger.info("Starting node execution", node_id=node_id, operator_type=operator_type)
        
        try:
            # 1. 获取对应的操作器
            if operator_type not in self.operators:
                raise ValueError(f"Unknown operator type: {operator_type}")
            
            operator = self.operators[operator_type]
            
            # 2. 准备输入数据
            input_data = self._prepare_input_data(node_config, context)
            
            # 3. 执行操作
            result = await self._execute_operator(operator, parameters, input_data, context, operator_type)
            
            # 4. 存储输出数据
            if result is not None:
                context.set_data(node_id, result)
            
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            
            # 5. 收集输出文件信息
            output_files = []
            if operator_type == "data_output":
                # Handle both old and new format for output operations
                output_operations = parameters.get("output_operations")
                if output_operations:
                    # New format with array of operations
                    for op in output_operations:
                        output_path = op.get("output_path")
                        if output_path:
                            output_files.append(output_path)
                else:
                    # Old format with direct output_path
                    output_path = parameters.get("output_path")
                    if output_path:
                        output_files.append(output_path)
            
            # 6. 记录执行信息
            execution_info = {
                "node_id": node_id,
                "operator_type": operator_type,
                "status": "completed",
                "output_shape": result.shape if isinstance(result, pd.DataFrame) else None,
                "output_size": result.memory_usage(deep=True).sum() if isinstance(result, pd.DataFrame) else 0,
                "execution_time": execution_time,
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "output_files": output_files
            }
            
            logger.info(
                "Node execution completed",
                node_id=node_id,
                operator_type=operator_type,
                output_shape=execution_info["output_shape"],
                execution_time=execution_time,
                output_files=output_files
            )
            
            return execution_info
            
        except Exception as e:
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            
            logger.error(
                "Node execution failed",
                node_id=node_id,
                operator_type=operator_type,
                error=str(e),
                execution_time=execution_time
            )
            
            # 记录错误信息
            execution_info = {
                "node_id": node_id,
                "operator_type": operator_type,
                "status": "failed",
                "error": str(e),
                "execution_time": execution_time,
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "output_files": []
            }
            
            raise
    
    def _prepare_input_data(self, node_config: Dict[str, Any], context: ExecutionContext) -> Dict[str, Any]:
        """准备输入数据"""
        upstream_task_ids = node_config.get('upstream_task_ids', [])
        input_data = {}
        
        for upstream_id in upstream_task_ids:
            # 从上下文获取上游节点的数据
            data = context.get_data(upstream_id)
            if data is not None:
                input_data[upstream_id] = data
            else:
                logger.warning(
                    "No data found for upstream node",
                    upstream_id=upstream_id,
                    current_node=node_config['node_id']
                )
        
        return input_data
    
    async def _execute_operator(
        self, 
        operator: BaseOperator, 
        parameters: Dict[str, Any], 
        input_data: Dict[str, pd.DataFrame],
        context: ExecutionContext,
        operator_type: str
    ) -> Optional[pd.DataFrame]:
        """执行操作器"""
        
        # 对于单输入操作器，优先使用第一个输入
        if len(input_data) == 1:
            primary_input = list(input_data.values())[0]
        elif len(input_data) > 1:
            primary_input = input_data  # 多输入情况
        else:
            primary_input = None  # 没有输入的情况（如数据输入节点）
        
        # 记录操作器执行开始
        logger.info(f"Executing {operator_type} operator", 
                   node_id=context.get_metadata("current_node_id", "unknown"),
                   operator_type=operator_type)
        
        # 执行操作
        if parameters.get('subtype'):
            # 如果指定了子类型，使用子类型执行
            result = await operator.execute_subtype(
                subtype=parameters['subtype'],
                parameters=parameters,
                data=primary_input,
                all_data=input_data,
                context=context
            )
        else:
            # 使用默认执行方法
            result = await operator.execute(
                parameters=parameters,
                data=primary_input,
                all_data=input_data,
                context=context
            )
        
        return result
    
    async def execute_with_error_handling(
        self,
        node_config: Dict[str, Any],
        context: Optional[ExecutionContext] = None,
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """带错误处理的节点执行"""
        
        if context is None:
            context = self.context
        
        retry_count = 0
        last_error = None
        
        while retry_count <= max_retries:
            try:
                return await self.execute_node(node_config, context)
                
            except Exception as e:
                last_error = e
                retry_count += 1
                
                if retry_count <= max_retries:
                    logger.warning(
                        "Node execution failed, retrying",
                        node_id=node_config['node_id'],
                        retry_count=retry_count,
                        error=str(e)
                    )
                    # 指数退避
                    await asyncio.sleep(2 ** retry_count)
                else:
                    logger.error(
                        "Node execution failed after all retries",
                        node_id=node_config['node_id'],
                        total_retries=retry_count,
                        error=str(e)
                    )
        
        # 所有重试都失败了
        raise last_error
    
    @contextmanager
    def memory_context(self, memory_limit_mb: int = 1000):
        """内存管理上下文"""
        import psutil
        import gc
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        try:
            yield
        finally:
            # 清理内存
            gc.collect()
            
            # 检查内存使用情况
            current_memory = process.memory_info().rss / 1024 / 1024  # MB
            memory_increase = current_memory - initial_memory
            
            logger.info(
                "Memory usage after node execution",
                initial_mb=initial_memory,
                current_mb=current_memory,
                increase_mb=memory_increase
            )
            
            # 如果内存增长过多，可以触发清理
            if memory_increase > memory_limit_mb * 0.8:  # 80%阈值
                logger.warning("High memory usage detected, triggering cleanup")
                gc.collect()
    
    def get_node_schema(self, node_config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """获取节点输出数据模式"""
        return node_config.get('output_schema')
    
    def validate_output_schema(
        self, 
        result: pd.DataFrame, 
        expected_schema: Optional[Dict[str, Any]]
    ) -> bool:
        """验证输出数据模式"""
        if expected_schema is None:
            return True
        
        # 检查列名
        expected_columns = expected_schema.get('columns', [])
        if expected_columns and not all(col in result.columns for col in expected_columns):
            logger.warning(
                "Output schema validation failed: missing columns",
                expected=expected_columns,
                actual=list(result.columns)
            )
            return False
        
        # 检查数据类型（可选）
        expected_dtypes = expected_schema.get('dtypes', {})
        if expected_dtypes:
            for col, expected_dtype in expected_dtypes.items():
                if col in result.columns:
                    actual_dtype = str(result[col].dtype)
                    if expected_dtype not in actual_dtype:
                        logger.warning(
                            "Output schema validation failed: incorrect dtype",
                            column=col,
                            expected=expected_dtype,
                            actual=actual_dtype
                        )
                        return False
        
        return True
    
    def get_execution_stats(self) -> Dict[str, Any]:
        """获取执行统计信息"""
        return {
            "context_data_count": len(self.context.data_store),
            "context_metadata_count": len(self.context.metadata),
            "available_operators": list(self.operators.keys())
        }