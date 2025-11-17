"""数据清洗操作器 - 处理数据清洗和预处理"""

from typing import Any, Dict, List, Optional, Union
import pandas as pd
import numpy as np
import structlog
import re
from collections import Counter

from app.operators.base import BaseOperator

logger = structlog.get_logger()


class DataCleaningOperator(BaseOperator):
    """数据清洗操作器"""
    
    def __init__(self):
        super().__init__()
        self.supported_subtypes = [
            "missing_value_handler", "duplicate_remover", "data_type_converter",
            "outlier_detector", "text_cleaner", "data_validator"
        ]
    
    async def execute(
        self,
        parameters: Dict[str, Any],
        data: Optional[pd.DataFrame] = None,
        all_data: Optional[Dict[str, pd.DataFrame]] = None,
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行数据清洗操作"""
        
        if not self.validate_data(data):
            raise ValueError("No valid data provided for cleaning")
        
        cleaning_operations = parameters.get("cleaning_operations", [])
        
        if not cleaning_operations:
            logger.warning("No cleaning operations specified")
            return data
        
        logger.info("开始执行数据清洗操作", operations_count=len(cleaning_operations))
        result = data.copy()
        
        for operation_config in cleaning_operations:
            operation = operation_config.get("operation")
            if operation:
                logger.info("执行清洗子操作", operation=operation)
                result = await self._execute_cleaning_operation(result, operation_config, context)
        
        logger.info("数据清洗操作完成", final_shape=result.shape)
        return result
    
    async def _execute_cleaning_operation(
        self,
        data: pd.DataFrame,
        operation_config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行单个清洗操作"""
        
        operation = operation_config.get("operation")
        
        logger.info("开始执行清洗子操作", operation=operation, config=operation_config)
        
        if operation == "handle_missing":
            return await self._execute_missing_value_handler(data, operation_config, context)
        elif operation == "remove_duplicates":
            return await self._execute_duplicate_remover(data, operation_config, context)
        elif operation == "data_type_conversion":
            return await self._execute_data_type_converter(data, operation_config, context)
        elif operation == "outlier_detection":
            return await self._execute_outlier_detector(data, operation_config, context)
        elif operation == "text_cleaning":
            return await self._execute_text_cleaner(data, operation_config, context)
        elif operation == "data_validation":
            return await self._execute_data_validator(data, operation_config, context)
        else:
            logger.warning(f"Unknown cleaning operation: {operation}")
            return data

    async def _execute_missing_value_handler(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """处理缺失值"""
        
        strategy = config.get("strategy", "drop")
        columns = config.get("columns", data.columns.tolist())
        fill_value = config.get("fill_value", 0)
        method = config.get("method", "ffill")  # ffill, bfill
        
        logger.info("处理缺失值", strategy=strategy, columns=columns)
        result = data.copy()
        
        if strategy == "drop":
            # 删除包含缺失值的行
            result = result.dropna(subset=columns)
            
        elif strategy == "fill":
            # 填充缺失值
            if isinstance(fill_value, dict):
                for col, value in fill_value.items():
                    if col in result.columns:
                        result[col] = result[col].fillna(value)
            else:
                result[columns] = result[columns].fillna(fill_value)
                
        elif strategy == "interpolate":
            # 插值填充
            result[columns] = result[columns].interpolate(method=method)
            
        elif strategy == "forward_fill":
            # 前向填充
            result[columns] = result[columns].fillna(method="ffill")
            
        elif strategy == "backward_fill":
            # 后向填充
            result[columns] = result[columns].fillna(method="bfill")
            
        elif strategy == "mean":
            # 均值填充
            for col in columns:
                if col in result.columns and pd.api.types.is_numeric_dtype(result[col]):
                    mean_value = result[col].mean()
                    result[col] = result[col].fillna(mean_value)
                    
        elif strategy == "median":
            # 中位数填充
            for col in columns:
                if col in result.columns and pd.api.types.is_numeric_dtype(result[col]):
                    median_value = result[col].median()
                    result[col] = result[col].fillna(median_value)
                    
        elif strategy == "mode":
            # 众数填充
            for col in columns:
                if col in result.columns:
                    mode_value = result[col].mode()
                    if not mode_value.empty:
                        result[col] = result[col].fillna(mode_value.iloc[0])
        
        # 记录清洗统计
        if context:
            original_nulls = data.isnull().sum().sum()
            new_nulls = result.isnull().sum().sum()
            context.set_metadata("missing_value_handling", {
                "strategy": strategy,
                "original_nulls": original_nulls,
                "remaining_nulls": new_nulls,
                "filled_nulls": original_nulls - new_nulls
            })
        
        return result
    
    async def _execute_duplicate_remover(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """去除重复数据"""
        
        subset = config.get("subset", None)
        keep = config.get("keep", "first")  # first, last, False
        inplace = config.get("inplace", False)
        
        logger.info("去除重复数据", subset=subset, keep=keep)
        result = data.copy() if not inplace else data
        
        # 记录原始信息
        original_count = len(result)
        
        # 去除重复
        result = result.drop_duplicates(subset=subset, keep=keep)
        
        # 记录统计信息
        if context:
            final_count = len(result)
            context.set_metadata("duplicate_removal", {
                "original_count": original_count,
                "final_count": final_count,
                "removed_count": original_count - final_count,
                "subset": subset,
                "keep": keep
            })
        
        return result
    
    async def _execute_data_type_converter(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """数据类型转换"""
        
        conversions = config.get("conversions", {})
        parse_dates = config.get("parse_dates", [])
        infer_objects = config.get("infer_objects", True)
        
        logger.info("数据类型转换", conversions=conversions, parse_dates=parse_dates)
        result = data.copy()
        
        # 执行转换
        for col, target_type in conversions.items():
            if col in result.columns:
                try:
                    if target_type == "datetime64[ns]":
                        result[col] = pd.to_datetime(result[col])
                    elif target_type == "category":
                        result[col] = result[col].astype("category")
                    else:
                        result[col] = result[col].astype(target_type)
                except Exception as e:
                    logger.warning(f"Failed to convert {col} to {target_type}: {e}")
        
        # 处理日期列
        for col in parse_dates:
            if col in result.columns:
                result[col] = pd.to_datetime(result[col])
        
        # 自动推断对象类型
        if infer_objects:
            result = result.infer_objects()
        
        # 记录转换统计
        if context:
            original_dtypes = data.dtypes.to_dict()
            new_dtypes = result.dtypes.to_dict()
            context.set_metadata("data_type_conversion", {
                "original_dtypes": original_dtypes,
                "new_dtypes": new_dtypes,
                "conversions_applied": conversions
            })
        
        return result
    
    async def _execute_outlier_detector(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """异常值检测"""
        
        columns = config.get("columns", data.select_dtypes(include=[np.number]).columns)
        method = config.get("method", "iqr")  # iqr, zscore, isolation_forest
        threshold = config.get("threshold", 1.5)
        action = config.get("action", "flag")  # flag, remove, cap
        
        logger.info("异常值检测", columns=columns, method=method, action=action)
        result = data.copy()
        outlier_info = {}
        
        for col in columns:
            if col not in result.columns or not pd.api.types.is_numeric_dtype(result[col]):
                continue
            
            if method == "iqr":
                Q1 = result[col].quantile(0.25)
                Q3 = result[col].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - threshold * IQR
                upper_bound = Q3 + threshold * IQR
                
                outliers = (result[col] < lower_bound) | (result[col] > upper_bound)
                
            elif method == "zscore":
                z_scores = np.abs((result[col] - result[col].mean()) / result[col].std())
                outliers = z_scores > threshold
                
            else:  # 默认使用IQR
                Q1 = result[col].quantile(0.25)
                Q3 = result[col].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - threshold * IQR
                upper_bound = Q3 + threshold * IQR
                outliers = (result[col] < lower_bound) | (result[col] > upper_bound)
            
            outlier_count = outliers.sum()
            outlier_info[col] = {
                "method": method,
                "threshold": threshold,
                "outlier_count": outlier_count,
                "outlier_percentage": (outlier_count / len(result)) * 100
            }
            
            # 根据动作处理异常值
            if action == "remove":
                result = result[~outliers]
            elif action == "cap":
                result.loc[outliers, col] = result[col].clip(
                    lower=result[col].min() if outliers.any() else None,
                    upper=result[col].max() if outliers.any() else None
                )
            # flag模式下不修改数据，只标记
        
        # 记录异常值检测统计
        if context:
            context.set_metadata("outlier_detection", {
                "method": method,
                "threshold": threshold,
                "action": action,
                "columns_analyzed": list(columns),
                "outlier_info": outlier_info
            })
        
        return result
    
    async def _execute_text_cleaner(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """文本数据清洗"""
        
        columns = config.get("columns", data.select_dtypes(include=['object']).columns)
        operations = config.get("operations", ["strip", "remove_special_chars"])
        
        logger.info("文本数据清洗", columns=columns, operations=operations)
        result = data.copy()
        cleaning_stats = {}
        
        for col in columns:
            if col not in result.columns:
                continue
                
            original_values = result[col].copy()
            
            for operation in operations:
                if operation == "strip":
                    result[col] = result[col].astype(str).str.strip()
                elif operation == "lowercase":
                    result[col] = result[col].astype(str).str.lower()
                elif operation == "uppercase":
                    result[col] = result[col].astype(str).str.upper()
                elif operation == "remove_special_chars":
                    result[col] = result[col].astype(str).apply(
                        lambda x: re.sub(r'[^\\w\\s]', '', x) if pd.notna(x) else x
                    )
                elif operation == "remove_numbers":
                    result[col] = result[col].astype(str).apply(
                        lambda x: re.sub(r'\\d+', '', x) if pd.notna(x) else x
                    )
                elif operation == "normalize_whitespace":
                    result[col] = result[col].astype(str).apply(
                        lambda x: re.sub(r'\\s+', ' ', x.strip()) if pd.notna(x) else x
                    )
            
            # 统计清洗前后变化
            changed = (original_values != result[col]).sum()
            cleaning_stats[col] = {
                "operations_applied": operations,
                "changed_values": changed,
                "total_values": len(original_values),
                "change_percentage": (changed / len(original_values)) * 100
            }
        
        # 记录文本清洗统计
        if context:
            context.set_metadata("text_cleaning", {
                "operations": operations,
                "columns_cleaned": list(columns),
                "cleaning_stats": cleaning_stats
            })
        
        return result
    
    async def _execute_data_validator(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """数据验证"""
        
        rules = config.get("validation_rules", {})
        strict_mode = config.get("strict_mode", False)
        
        logger.info("数据验证", rules_count=len(rules), strict_mode=strict_mode)
        validation_results = {
            "total_rows": len(data),
            "valid_rows": len(data),
            "validation_errors": {}
        }
        
        for column, column_rules in rules.items():
            if column not in data.columns:
                continue
                
            errors = []
            
            # 检查空值规则
            if "allow_nulls" in column_rules and not column_rules["allow_nulls"]:
                null_count = data[column].isnull().sum()
                if null_count > 0:
                    errors.append(f"Contains {null_count} null values")
            
            # 检查数据类型
            if "expected_type" in column_rules:
                expected_type = column_rules["expected_type"]
                actual_type = str(data[column].dtype)
                if expected_type not in actual_type:
                    errors.append(f"Expected {expected_type}, got {actual_type}")
            
            # 检查数值范围
            if "min_value" in column_rules:
                min_val = column_rules["min_value"]
                below_min = (data[column] < min_val).sum()
                if below_min > 0:
                    errors.append(f"{below_min} values below minimum ({min_val})")
            
            if "max_value" in column_rules:
                max_val = column_rules["max_value"]
                above_max = (data[column] > max_val).sum()
                if above_max > 0:
                    errors.append(f"{above_max} values above maximum ({max_val})")
            
            # 检查唯一性
            if "allow_duplicates" in column_rules and not column_rules["allow_duplicates"]:
                duplicate_count = data[column].duplicated().sum()
                if duplicate_count > 0:
                    errors.append(f"Contains {duplicate_count} duplicate values")
            
            # 检查正则表达式
            if "regex_pattern" in column_rules:
                pattern = column_rules["regex_pattern"]
                valid_count = data[column].astype(str).str.match(pattern).sum()
                invalid_count = len(data) - valid_count
                if invalid_count > 0:
                    errors.append(f"{invalid_count} values don't match pattern: {pattern}")
            
            if errors:
                validation_results["validation_errors"][column] = errors
                validation_results["valid_rows"] -= len(data)
        
        # 记录验证结果
        if context:
            context.set_metadata("data_validation", validation_results)
        
        # 严格模式下抛出异常
        if strict_mode and validation_results["validation_errors"]:
            raise ValueError(f"Data validation failed: {validation_results['validation_errors']}")
        
        return data
    
    def get_cleaning_summary(self, original_data: pd.DataFrame, cleaned_data: pd.DataFrame) -> Dict[str, Any]:
        """获取清洗摘要"""
        
        summary = {
            "original_shape": original_data.shape,
            "cleaned_shape": cleaned_data.shape,
            "rows_removed": len(original_data) - len(cleaned_data),
            "columns_unchanged": len(set(original_data.columns) & set(cleaned_data.columns)),
            "memory_usage_reduction": original_data.memory_usage(deep=True).sum() - 
                                   cleaned_data.memory_usage(deep=True).sum()
        }
        
        return summary