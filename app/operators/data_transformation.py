"""数据转换操作器 - 处理数据转换和变换"""

from typing import Any, Dict, List, Optional, Union
import pandas as pd
import numpy as np
import structlog
from datetime import datetime, timedelta

from app.operators.base import BaseOperator

logger = structlog.get_logger()


class DataTransformationOperator(BaseOperator):
    """数据转换操作器"""
    
    def __init__(self):
        super().__init__()
        self.supported_subtypes = [
            "column_renamer", "column_selector", "row_filter", "data_pivot",
            "data_melt", "value_mapping", "date_processor", "math_operation"
        ]
    
    async def execute(
        self,
        parameters: Dict[str, Any],
        data: Optional[pd.DataFrame] = None,
        all_data: Optional[Dict[str, pd.DataFrame]] = None,
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行数据转换操作"""
        
        if not self.validate_data(data):
            raise ValueError("No valid data provided for transformation")
        
        transformation_operations = parameters.get("transformation_operations", [])
        
        if not transformation_operations:
            logger.warning("No transformation operations specified")
            return data
        
        logger.info("开始执行数据转换操作", operations_count=len(transformation_operations))
        result = data.copy()
        
        for operation_config in transformation_operations:
            operation = operation_config.get("operation")
            if operation:
                logger.info("执行转换子操作", operation=operation)
                result = await self._execute_transformation_operation(result, operation_config, context)
        
        logger.info("数据转换操作完成", final_shape=result.shape)
        return result
    
    async def _execute_transformation_operation(
        self,
        data: pd.DataFrame,
        operation_config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行单个转换操作"""
        
        operation = operation_config.get("operation")
        
        logger.info("开始执行转换子操作", operation=operation, config=operation_config)
        
        if operation == "rename_columns":
            return await self._execute_column_renamer(data, operation_config, context)
        elif operation == "select_columns":
            return await self._execute_column_selector(data, operation_config, context)
        elif operation == "filter_rows":
            return await self._execute_row_filter(data, operation_config, context)
        elif operation == "pivot_table":
            return await self._execute_data_pivot(data, operation_config, context)
        elif operation == "melt_data":
            return await self._execute_data_melt(data, operation_config, context)
        elif operation == "map_values":
            return await self._execute_value_mapping(data, operation_config, context)
        elif operation == "process_dates":
            return await self._execute_date_processor(data, operation_config, context)
        elif operation == "math_operation":
            return await self._execute_math_operation(data, operation_config, context)
        else:
            logger.warning(f"Unknown transformation operation: {operation}")
            return data

    async def _execute_column_renamer(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """重命名列"""
        
        columns_mapping = config.get("columns_mapping", {})
        
        logger.info("重命名列", mappings=columns_mapping)
        
        if not columns_mapping:
            return data
        
        result = data.rename(columns=columns_mapping)
        
        # 记录转换统计
        if context:
            context.set_metadata("column_renaming", {
                "original_columns": list(data.columns),
                "new_columns": list(result.columns),
                "mappings_applied": columns_mapping
            })
        
        return result
    
    async def _execute_column_selector(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """选择列"""
        
        columns = config.get("columns", [])
        include_pattern = config.get("include_pattern", None)
        exclude_pattern = config.get("exclude_pattern", None)
        include_regex = config.get("include_regex", None)
        
        logger.info("选择列", 
                   columns=columns, 
                   include_pattern=include_pattern,
                   exclude_pattern=exclude_pattern,
                   include_regex=include_regex)
        
        result = data.copy()
        
        if columns:
            # 指定列名选择
            existing_columns = [col for col in columns if col in data.columns]
            result = data[existing_columns]
            
        elif include_pattern:
            # 按模式选择列
            result = data[[col for col in data.columns if include_pattern in col]]
            
        elif exclude_pattern:
            # 排除指定模式的列
            result = data[[col for col in data.columns if exclude_pattern not in col]]
            
        elif include_regex:
            # 按正则表达式选择列
            import re
            result = data[[col for col in data.columns if re.search(include_regex, col)]]
        
        # 记录转换统计
        if context:
            context.set_metadata("column_selection", {
                "original_columns": len(data.columns),
                "selected_columns": len(result.columns),
                "selection_method": "columns" if columns else 
                                  "include_pattern" if include_pattern else
                                  "exclude_pattern" if exclude_pattern else "include_regex"
            })
        
        return result
    
    async def _execute_row_filter(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """过滤行"""
        
        condition = config.get("condition", "")
        query_string = config.get("query_string", condition)
        filters = config.get("filters", {})
        
        logger.info("过滤行", query_string=query_string, filters=filters)
        
        result = data.copy()
        applied_filters = []
        
        if query_string:
            # 使用pandas查询字符串
            try:
                result = result.query(query_string)
                applied_filters.append(f"query: {query_string}")
            except Exception as e:
                logger.error("Query filter failed", query=query_string, error=str(e))
        
        if filters:
            # 使用字典式过滤
            for column, filter_value in filters.items():
                if column in result.columns:
                    if isinstance(filter_value, list):
                        result = result[result[column].isin(filter_value)]
                    else:
                        result = result[result[column] == filter_value]
                    applied_filters.append(f"{column}={filter_value}")
        
        # 记录过滤统计
        if context:
            context.set_metadata("row_filtering", {
                "original_rows": len(data),
                "filtered_rows": len(result),
                "filters_applied": applied_filters
            })
        
        return result
    
    async def _execute_data_pivot(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """数据透视表"""
        
        index = config.get("index", [])
        columns = config.get("columns", [])
        values = config.get("values", [])
        aggfunc = config.get("aggfunc", "sum")
        
        logger.info("数据透视表", 
                   index=index, 
                   columns=columns, 
                   values=values, 
                   aggfunc=aggfunc)
        
        if not all([index, columns, values]):
            logger.warning("Insufficient parameters for pivot operation")
            return data
        
        try:
            result = data.pivot_table(
                index=index,
                columns=columns,
                values=values,
                aggfunc=aggfunc,
                fill_value=0
            ).reset_index()
            
            # 记录转换统计
            if context:
                context.set_metadata("data_pivot", {
                    "input_shape": data.shape,
                    "output_shape": result.shape,
                    "index": index,
                    "columns": columns,
                    "values": values,
                    "aggfunc": aggfunc
                })
            
            return result
            
        except Exception as e:
            logger.error("Pivot operation failed", error=str(e))
            return data
    
    async def _execute_data_melt(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """数据融化（宽格式转长格式）"""
        
        id_vars = config.get("id_vars", [])
        value_vars = config.get("value_vars", [])
        var_name = config.get("var_name", "variable")
        value_name = config.get("value_name", "value")
        
        logger.info("数据融化",
                   id_vars=id_vars,
                   value_vars=value_vars,
                   var_name=var_name,
                   value_name=value_name)
        
        try:
            result = pd.melt(
                data,
                id_vars=id_vars,
                value_vars=value_vars if value_vars else None,
                var_name=var_name,
                value_name=value_name
            )
            
            # 记录转换统计
            if context:
                context.set_metadata("data_melt", {
                    "input_shape": data.shape,
                    "output_shape": result.shape,
                    "id_vars": id_vars,
                    "value_vars": value_vars,
                    "var_name": var_name,
                    "value_name": value_name
                })
            
            return result
            
        except Exception as e:
            logger.error("Melt operation failed", error=str(e))
            return data
    
    async def _execute_value_mapping(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """值映射转换"""
        
        column_mappings = config.get("column_mappings", {})
        default_value = config.get("default_value", None)
        
        logger.info("值映射转换", column_mappings=column_mappings, default_value=default_value)
        
        result = data.copy()
        mapping_stats = {}
        
        for column, mapping in column_mappings.items():
            if column in result.columns:
                original_values = result[column].copy()
                
                if default_value is not None:
                    # 使用fillna处理未映射的值
                    result[column] = result[column].map(mapping).fillna(default_value)
                else:
                    result[column] = result[column].map(mapping)
                
                # 统计映射变化
                changed = (original_values != result[column]).sum()
                mapping_stats[column] = {
                    "original_unique_values": original_values.nunique(),
                    "mapped_values": changed,
                    "mapping_size": len(mapping)
                }
        
        # 记录映射统计
        if context:
            context.set_metadata("value_mapping", {
                "columns_mapped": list(column_mappings.keys()),
                "mapping_stats": mapping_stats
            })
        
        return result
    
    async def _execute_date_processor(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """日期处理"""
        
        date_columns = config.get("date_columns", [])
        operations = config.get("operations", ["parse"])
        output_format = config.get("output_format", "%Y-%m-%d")
        
        logger.info("日期处理", 
                   date_columns=date_columns,
                   operations=operations,
                   output_format=output_format)
        
        result = data.copy()
        processing_stats = {}
        
        for column in date_columns:
            if column not in result.columns:
                continue
            
            original_dtype = str(result[column].dtype)
            
            for operation in operations:
                if operation == "parse":
                    # 解析日期
                    result[column] = pd.to_datetime(result[column])
                elif operation == "format":
                    # 格式化日期
                    result[column] = result[column].dt.strftime(output_format)
                elif operation == "extract_year":
                    result[f"{column}_year"] = result[column].dt.year
                elif operation == "extract_month":
                    result[f"{column}_month"] = result[column].dt.month
                elif operation == "extract_day":
                    result[f"{column}_day"] = result[column].dt.day
                elif operation == "extract_weekday":
                    result[f"{column}_weekday"] = result[column].dt.weekday
                elif operation == "extract_quarter":
                    result[f"{column}_quarter"] = result[column].dt.quarter
            
            processing_stats[column] = {
                "original_dtype": original_dtype,
                "operations_applied": operations,
                "new_dtype": str(result[column].dtype)
            }
        
        # 记录日期处理统计
        if context:
            context.set_metadata("date_processing", {
                "date_columns_processed": date_columns,
                "processing_stats": processing_stats
            })
        
        return result
    
    async def _execute_math_operation(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """数学运算"""
        
        operations = config.get("operations", [])
        
        logger.info("数学运算", operations_count=len(operations))
        
        result = data.copy()
        operation_stats = []
        
        for op_config in operations:
            operation_type = op_config.get("type")
            source_columns = op_config.get("source_columns", [])
            target_column = op_config.get("target_column")
            
            if not target_column:
                continue
            
            try:
                if operation_type == "add":
                    result[target_column] = data[source_columns].sum(axis=1)
                elif operation_type == "subtract":
                    if len(source_columns) >= 2:
                        result[target_column] = data[source_columns[0]] - data[source_columns[1]]
                elif operation_type == "multiply":
                    result[target_column] = data[source_columns].prod(axis=1)
                elif operation_type == "divide":
                    if len(source_columns) >= 2:
                        divisor = data[source_columns[1]].replace(0, np.nan)
                        result[target_column] = data[source_columns[0]] / divisor
                elif operation_type == "percentage":
                    if len(source_columns) >= 2:
                        result[target_column] = (data[source_columns[0]] / data[source_columns[1]]) * 100
                elif operation_type == "log":
                    if source_columns:
                        result[target_column] = np.log(data[source_columns[0]])
                elif operation_type == "sqrt":
                    if source_columns:
                        result[target_column] = np.sqrt(data[source_columns[0]])
                elif operation_type == "abs":
                    if source_columns:
                        result[target_column] = abs(data[source_columns[0]])
                
                operation_stats.append({
                    "operation": operation_type,
                    "source_columns": source_columns,
                    "target_column": target_column,
                    "success": True
                })
                
            except Exception as e:
                logger.error("Math operation failed", 
                           operation=operation_type, 
                           error=str(e))
                operation_stats.append({
                    "operation": operation_type,
                    "source_columns": source_columns,
                    "target_column": target_column,
                    "success": False,
                    "error": str(e)
                })
        
        # 记录运算统计
        if context:
            context.set_metadata("math_operations", {
                "total_operations": len(operations),
                "successful_operations": len([op for op in operation_stats if op["success"]]),
                "operation_details": operation_stats
            })
        
        return result