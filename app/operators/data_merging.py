"""数据合并操作器 - 处理数据表连接和合并"""

from typing import Any, Dict, List, Optional, Union
import pandas as pd
import numpy as np
import structlog

from app.operators.base import BaseOperator

logger = structlog.get_logger()


class DataMergingOperator(BaseOperator):
    """数据合并操作器"""
    
    def __init__(self):
        super().__init__()
        self.supported_subtypes = [
            "table_joiner", "table_concatenator", "data_merger", "join_multiple"
        ]
    
    async def execute(
        self,
        parameters: Dict[str, Any],
        data: Optional[pd.DataFrame] = None,
        all_data: Optional[Dict[str, pd.DataFrame]] = None,
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行数据合并操作"""
        
        if not all_data or len(all_data) < 2:
            raise ValueError("Need at least 2 DataFrames for merging")
        
        # Check if we have merge operations (new format) or direct parameters (old format)
        merge_operations = parameters.get("merge_operations")
        
        if merge_operations:
            # New format with merge_operations array
            logger.info("开始执行数据合并操作", operations_count=len(merge_operations))
            
            # For now, we'll process the first operation
            # In the future, we might want to process all operations
            if len(merge_operations) > 0:
                operation_config = merge_operations[0]
                operation = operation_config.get("operation", "join")
                
                logger.info("执行合并子操作", operation=operation)
                
                # Process the operation with the provided config
                if operation == "join":
                    return await self._execute_join_operation(operation_config, all_data, context)
                elif operation == "concat":
                    return await self._execute_concat_operation(operation_config, all_data, context)
                else:
                    raise ValueError(f"Unsupported merge operation: {operation}")
            else:
                raise ValueError("No merge operations provided")
        else:
            # Old format with direct parameters
            merge_operation = parameters.get("operation", "join")
            
            logger.info("开始执行数据合并操作", operation=merge_operation, dataframes_count=len(all_data))
            
            if merge_operation == "join":
                return await self._execute_table_joiner(parameters, all_data, context)
            elif merge_operation == "concat":
                return await self._execute_table_concatenator(parameters, all_data, context)
            elif merge_operation == "merge_multiple":
                return await self._execute_merge_multiple(parameters, all_data, context)
            else:
                raise ValueError(f"Unknown merge operation: {merge_operation}")
    
    async def _execute_join_operation(
        self,
        operation_config: Dict[str, Any],
        all_data: Dict[str, pd.DataFrame],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行连接操作"""
        
        # 获取连接参数
        left_table = operation_config.get("left_table")
        right_table = operation_config.get("right_table")
        join_type = operation_config.get("join_type", "inner")
        left_on = operation_config.get("left_on")
        right_on = operation_config.get("right_on")
        on = operation_config.get("on")
        suffixes = operation_config.get("suffixes", ("_x", "_y"))
        
        logger.info("执行表连接操作", 
                   left_table=left_table,
                   right_table=right_table,
                   join_type=join_type,
                   left_on=left_on,
                   right_on=right_on,
                   on=on)

        # 获取要合并的DataFrame
        if left_table not in all_data:
            raise ValueError(f"Left table '{left_table}' not found in data")
        
        if right_table not in all_data:
            raise ValueError(f"Right table '{right_table}' not found in data")
        
        left_df = all_data[left_table]
        right_df = all_data[right_table]
        
        # 确定连接键
        if on:
            # 使用相同的键名连接
            join_key = on
            left_on_key = right_on_key = on
        else:
            # 使用不同的键名连接
            left_on_key = left_on
            right_on_key = right_on
            
            if not left_on_key or not right_on_key:
                raise ValueError("Either 'on' or both 'left_on' and 'right_on' must be specified")
        
        # 检查连接键是否存在
        if left_on_key not in left_df.columns:
            raise ValueError(f"Left join key '{left_on_key}' not found in DataFrame '{left_table}'")
        
        if right_on_key not in right_df.columns:
            raise ValueError(f"Right join key '{right_on_key}' not found in DataFrame '{right_table}'")
        
        try:
            # 执行连接
            result = pd.merge(
                left_df,
                right_df,
                left_on=left_on_key,
                right_on=right_on_key,
                how=join_type,
                suffixes=suffixes
            )
            
            logger.info(
                "Successfully joined tables",
                left_table=left_table,
                right_table=right_table,
                left_shape=left_df.shape,
                right_shape=right_df.shape,
                result_shape=result.shape,
                join_type=join_type
            )
            
            # 记录连接统计
            if context:
                context.set_metadata("table_join", {
                    "operation": "join",
                    "left_table": left_table,
                    "right_table": right_table,
                    "join_type": join_type,
                    "left_shape": left_df.shape,
                    "right_shape": right_df.shape,
                    "result_shape": result.shape,
                    "join_keys": {
                        "left_on": left_on_key,
                        "right_on": right_on_key
                    }
                })
            
            return result
            
        except Exception as e:
            logger.error("Join operation failed", error=str(e))
            raise
    
    async def _execute_concat_operation(
        self,
        operation_config: Dict[str, Any],
        all_data: Dict[str, pd.DataFrame],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行连接操作"""
        
        # 获取连接参数
        tables = operation_config.get("tables", list(all_data.keys()))
        axis = operation_config.get("axis", 0)  # 0=行连接, 1=列连接
        ignore_index = operation_config.get("ignore_index", True)
        sort = operation_config.get("sort", False)
        join_type = operation_config.get("join", "outer")  # outer, inner
        
        logger.info("执行表连接操作",
                   tables=tables,
                   axis=axis,
                   ignore_index=ignore_index,
                   sort=sort,
                   join=join_type)

        # 获取要连接的DataFrame
        dataframes = []
        for table_name in tables:
            if table_name in all_data:
                dataframes.append(all_data[table_name])
            else:
                logger.warning(f"Table '{table_name}' not found in data")
        
        if len(dataframes) < 2:
            raise ValueError("Need at least 2 DataFrames for concatenation")
        
        try:
            result = pd.concat(
                dataframes,
                axis=axis,
                ignore_index=ignore_index,
                sort=sort,
                join=join_type
            )
            
            logger.info(
                "Successfully concatenated DataFrames",
                dataframe_count=len(dataframes),
                axis=axis,
                final_shape=result.shape
            )
            
            # 记录连接统计
            if context:
                context.set_metadata("table_concat", {
                    "operation": "concatenation",
                    "dataframe_count": len(dataframes),
                    "axis": axis,
                    "original_shapes": [df.shape for df in dataframes],
                    "final_shape": result.shape,
                    "join_type": join_type
                })
            
            return result
            
        except Exception as e:
            logger.error("Concatenation operation failed", error=str(e))
            raise
    
    async def _execute_table_joiner(
        self,
        parameters: Dict[str, Any],
        all_data: Dict[str, pd.DataFrame],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行表连接操作"""
        
        # 获取连接参数
        left_key = parameters.get("left_key")
        right_key = parameters.get("right_key")
        how = parameters.get("how", "inner")  # inner, outer, left, right
        on = parameters.get("on", None)  # 相同键名
        suffixes = parameters.get("suffixes", ("_x", "_y"))
        validate = parameters.get("validate", None)  # one_to_one, one_to_many, many_to_one, many_to_many
        
        logger.info("执行表连接操作", 
                   left_key=left_key,
                   right_key=right_key,
                   how=how,
                   on=on)

        # 获取要合并的DataFrame
        data_keys = list(all_data.keys())
        if len(data_keys) < 2:
            raise ValueError("Need at least 2 DataFrames for join operation")
        
        left_df = all_data[data_keys[0]]
        
        # 合并所有其他DataFrame
        result = left_df
        for key in data_keys[1:]:
            right_df = all_data[key]
            
            # 确定连接键
            if on and left_key is None and right_key is None:
                # 使用相同的键名连接
                join_key = on
                left_on = right_on = on
            else:
                # 使用不同的键名连接
                left_on = left_key or f"{key}_id"
                right_on = right_key or f"{key}_id"
            
            # 检查连接键是否存在
            if left_on not in result.columns:
                logger.warning(f"Left join key '{left_on}' not found in DataFrame")
                continue
            
            if right_on not in right_df.columns:
                logger.warning(f"Right join key '{right_on}' not found in DataFrame")
                continue
            
            try:
                # 执行连接
                result = pd.merge(
                    result,
                    right_df,
                    left_on=left_on,
                    right_on=right_on,
                    how=how,
                    suffixes=suffixes,
                    validate=validate
                )
                
                logger.info(
                    f"Successfully joined {key}",
                    left_shape=result.shape,
                    right_shape=right_df.shape,
                    how=how
                )
                
            except Exception as e:
                logger.error(f"Join operation failed for {key}", error=str(e))
                continue
        
        # 记录连接统计
        if context:
            context.set_metadata("table_join", {
                "operation": "join",
                "left_dataframe_key": data_keys[0],
                "right_dataframe_keys": data_keys[1:],
                "how": how,
                "original_shape": left_df.shape,
                "final_shape": result.shape,
                "join_keys": {
                    "left_key": left_on if 'left_on' in locals() else on,
                    "right_key": right_on if 'right_on' in locals() else on
                }
            })
        
        return result
    
    async def _execute_table_concatenator(
        self,
        parameters: Dict[str, Any],
        all_data: Dict[str, pd.DataFrame],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行表连接操作"""
        
        # 获取连接参数
        axis = parameters.get("axis", 0)  # 0=行连接, 1=列连接
        ignore_index = parameters.get("ignore_index", True)
        sort = parameters.get("sort", False)
        join = parameters.get("join", "outer")  # outer, inner
        sort_categories = parameters.get("sort_categories", False)
        ignore_duplicates = parameters.get("ignore_duplicates", True)
        
        logger.info("执行表连接操作",
                   axis=axis,
                   ignore_index=ignore_index,
                   sort=sort,
                   join=join)

        # 转换为DataFrame列表
        dataframes = list(all_data.values())
        
        if len(dataframes) < 2:
            raise ValueError("Need at least 2 DataFrames for concatenation")
        
        try:
            result = pd.concat(
                dataframes,
                axis=axis,
                ignore_index=ignore_index,
                sort=sort,
                join=join,
                sort_categories=sort_categories
            )
            
            # 如果启用去重
            if ignore_duplicates and axis == 0:
                original_shape = result.shape
                if ignore_index:
                    result = result.drop_duplicates()
                else:
                    result = result.drop_duplicates(ignore_index)
                
                removed_rows = original_shape[0] - result.shape[0] if axis == 0 else 0
            else:
                removed_rows = 0
            
            # 记录连接统计
            if context:
                context.set_metadata("table_concat", {
                    "operation": "concatenation",
                    "dataframe_count": len(dataframes),
                    "axis": axis,
                    "original_shapes": [df.shape for df in dataframes],
                    "final_shape": result.shape,
                    "join_type": join,
                    "duplicates_removed": removed_rows
                })
            
            logger.info(
                "Successfully concatenated DataFrames",
                dataframe_count=len(dataframes),
                axis=axis,
                final_shape=result.shape
            )
            
            return result
            
        except Exception as e:
            logger.error("Concatenation operation failed", error=str(e))
            raise

    async def _execute_merge_multiple(
        self,
        parameters: Dict[str, Any],
        all_data: Dict[str, pd.DataFrame],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行多表合并"""
        
        # 获取合并参数
        merge_order = parameters.get("merge_order", list(all_data.keys()))
        merge_configs = parameters.get("merge_configs", {})
        final_operations = parameters.get("final_operations", {})
        
        logger.info("执行多表合并",
                   merge_order=merge_order,
                   merge_configs_count=len(merge_configs),
                   final_operations_count=len(final_operations))

        # 按指定顺序合并
        dataframes = []
        for key in merge_order:
            if key in all_data:
                df = all_data[key].copy()
                df["source_table"] = key  # 添加来源表标识
                dataframes.append(df)
            else:
                logger.warning(f"DataFrame key '{key}' not found in all_data")
        
        if len(dataframes) < 2:
            raise ValueError("Need at least 2 DataFrames for multiple merge")
        
        # 逐步合并
        result = dataframes[0]
        merge_stats = []
        
        for i in range(1, len(dataframes)):
            current_df = dataframes[i]
            next_df = dataframes[i + 1] if i + 1 < len(dataframes) else None
            
            # 获取合并配置
            config = merge_configs.get(f"merge_{i}", {})
            how = config.get("how", "inner")
            on = config.get("on")
            
            if next_df is None:
                # 最后一个DataFrame，直接连接
                result = pd.concat([result, current_df], ignore_index=True)
            else:
                # 使用连接键合并
                if not on:
                    # 寻找共同的列名
                    common_cols = list(set(result.columns) & set(current_df.columns))
                    if common_cols:
                        on = common_cols[0]  # 使用第一个共同列
                    else:
                        # 没有共同列，追加
                        result = pd.concat([result, current_df], ignore_index=True)
                        continue
                
                try:
                    before_shape = result.shape
                    result = pd.merge(result, current_df, on=on, how=how, suffixes=("", f"_{i}"))
                    
                    merge_stats.append({
                        "merge_step": i,
                        "before_shape": before_shape,
                        "after_shape": result.shape,
                        "join_key": on,
                        "how": how
                    })
                    
                except Exception as e:
                    logger.error(f"Merge step {i} failed", error=str(e))
                    # 合并失败时使用追加
                    result = pd.concat([result, current_df], ignore_index=True)
        
        # 执行最终操作
        if final_operations:
            result = await self._apply_final_operations(result, final_operations, context)
        
        # 记录多表合并统计
        if context:
            context.set_metadata("multiple_merge", {
                "operation": "multiple_merge",
                "dataframe_count": len(dataframes),
                "merge_order": merge_order,
                "merge_steps": len(merge_stats),
                "merge_stats": merge_stats,
                "final_shape": result.shape
            })
        
        logger.info(
            "Successfully completed multiple merge",
            dataframe_count=len(dataframes),
            final_shape=result.shape
        )
        
        return result
    
    async def _apply_final_operations(
        self,
        data: pd.DataFrame,
        operations: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """应用最终操作"""
        
        result = data.copy()
        operation_results = []
        
        for operation_name, operation_config in operations.items():
            try:
                if operation_name == "drop_source_column":
                    # 删除来源表标识列
                    if "source_table" in result.columns:
                        result = result.drop("source_table", axis=1)
                        operation_results.append({"operation": "drop_source_column", "success": True})
                
                elif operation_name == "consolidate_duplicates":
                    # 合并重复记录
                    if "source_table" in result.columns:
                        id_columns = [col for col in result.columns if col != "source_table"]
                        if id_columns:
                            # 按ID分组，保留第一个非空值
                            for col in id_columns:
                                if col in result.columns:
                                    result[col] = result.groupby(id_columns)[col].first()
                            
                            result = result.drop_duplicates(subset=id_columns)
                            operation_results.append({"operation": "consolidate_duplicates", "success": True})
                
                elif operation_name == "aggregate_counts":
                    # 按来源表统计
                    if "source_table" in result.columns:
                        count_summary = result["source_table"].value_counts().reset_index()
                        count_summary.columns = ["source_table", "record_count"]
                        operation_results.append({
                            "operation": "aggregate_counts",
                            "success": True,
                            "summary": count_summary.to_dict("records")
                        })
                
            except Exception as e:
                logger.error(f"Final operation '{operation_name}' failed", error=str(e))
                operation_results.append({
                    "operation": operation_name,
                    "success": False,
                    "error": str(e)
                })
        
        # 记录最终操作统计
        if context:
            context.set_metadata("final_operations", {
                "operations_applied": list(operations.keys()),
                "operation_results": operation_results
            })
        
        return result
    
    def validate_merge_compatibility(
        self,
        dataframes: List[pd.DataFrame],
        merge_type: str = "join"
    ) -> Dict[str, Any]:
        """验证合并兼容性"""
        
        compatibility_report = {
            "compatible": True,
            "issues": [],
            "recommendations": []
        }
        
        if merge_type == "join":
            # 检查连接兼容性
            all_columns = [set(df.columns) for df in dataframes]
            common_columns = set.intersection(*all_columns)
            
            if not common_columns:
                compatibility_report["compatible"] = False
                compatibility_report["issues"].append("No common columns found for join operation")
                compatibility_report["recommendations"].append("Consider using concatenation instead of join")
            else:
                compatibility_report["common_columns"] = list(common_columns)
        
        elif merge_type == "concat":
            # 检查连接兼容性
            if not dataframes:
                compatibility_report["compatible"] = False
                compatibility_report["issues"].append("No DataFrames provided for concatenation")
                return compatibility_report

            # 对于 concat 操作，主要检查:
            # 1. 是否至少有两个 DataFrame
            if len(dataframes) < 2:
                compatibility_report["compatible"] = False
                compatibility_report["issues"].append("Need at least 2 DataFrames for concatenation")
                compatibility_report["recommendations"].append("Provide at least 2 DataFrames for concatenation")

            # 2. 检查所有 DataFrame 是否为空
            all_empty = all(df.empty for df in dataframes)
            if all_empty:
                compatibility_report["compatible"] = False
                compatibility_report["issues"].append("All DataFrames are empty")
                compatibility_report["recommendations"].append("Ensure at least one DataFrame contains data")

            # 3. 收集列信息用于轴兼容性检查
            all_columns = [list(df.columns) for df in dataframes if not df.empty]
            
            if all_columns:
                # 如果是垂直连接(axis=0)，检查是否有足够的共同列
                # 如果是水平连接(axis=1)，只需要确保数据有效
                
                # 添加列信息到报告
                compatibility_report["column_info"] = {
                    "dataframe_count": len(dataframes),
                    "non_empty_dataframes": len(all_columns),
                    "columns_per_df": all_columns
                }

                # 检查列差异（对于垂直连接更有意义）
                if all_columns:
                    common_columns = set(all_columns[0])
                    for cols in all_columns[1:]:
                        common_columns &= set(cols)
                    
                    compatibility_report["common_columns_count"] = len(common_columns)
                    
                    if len(common_columns) == 0 and len(all_columns) > 1:
                        compatibility_report["warnings"] = compatibility_report.get("warnings", []) + [
                            "No common columns found between DataFrames. "
                            "This is fine for concatenation but may result in sparse data."
                        ]

        return compatibility_report
