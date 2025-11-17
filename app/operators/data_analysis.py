"""数据分析操作器 - 进行数据统计和分析"""

from typing import Any, Dict, List, Optional, Union
import pandas as pd
import numpy as np
import structlog
from scipy import stats
import warnings

from app.operators.base import BaseOperator

logger = structlog.get_logger()


class DataAnalysisOperator(BaseOperator):
    """数据分析操作器"""
    
    def __init__(self):
        super().__init__()
        self.supported_subtypes = [
            "groupby_aggregator", "descriptive_stats", "correlation_analysis",
            "trend_analysis", "statistical_tests", "time_series_analysis"
        ]
    
    async def execute(
        self,
        parameters: Dict[str, Any],
        data: Optional[pd.DataFrame] = None,
        all_data: Optional[Dict[str, pd.DataFrame]] = None,
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行数据分析操作"""
        
        if not self.validate_data(data):
            raise ValueError("No valid data provided for analysis")
        
        analysis_operations = parameters.get("analysis_operations", [])
        
        if not analysis_operations:
            logger.warning("No analysis operations specified")
            return data
        
        logger.info("开始执行数据分析操作", operations_count=len(analysis_operations))
        results = []
        
        for operation_config in analysis_operations:
            operation = operation_config.get("operation")
            if operation:
                logger.info("执行分析子操作", operation=operation)
                result = await self._execute_analysis_operation(data, operation_config, context)
                if result is not None:
                    results.append(result)
        
        # 合并所有分析结果
        if results:
            # 如果结果是DataFrame，尝试合并
            if all(isinstance(r, pd.DataFrame) for r in results):
                # 使用concat合并，保留所有列
                final_result = pd.concat(results, axis=0, ignore_index=True)
            else:
                # 如果结果不是DataFrame，返回第一个结果
                final_result = results[0]
        else:
            final_result = data
        
        logger.info("数据分析操作完成", final_shape=final_result.shape)
        return final_result
    
    async def _execute_analysis_operation(
        self,
        data: pd.DataFrame,
        operation_config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> Optional[pd.DataFrame]:
        """执行单个分析操作"""
        
        operation = operation_config.get("operation")
        
        logger.info("开始执行分析子操作", operation=operation, config=operation_config)
        
        if operation == "groupby_analysis":
            return await self._execute_groupby_aggregator(data, operation_config, context)
        elif operation == "descriptive_analysis":
            return await self._execute_descriptive_stats(data, operation_config, context)
        elif operation == "correlation_analysis":
            return await self._execute_correlation_analysis(data, operation_config, context)
        elif operation == "trend_analysis":
            return await self._execute_trend_analysis(data, operation_config, context)
        elif operation == "statistical_tests":
            return await self._execute_statistical_tests(data, operation_config, context)
        elif operation == "time_series_analysis":
            return await self._execute_time_series_analysis(data, operation_config, context)
        else:
            logger.warning(f"Unknown analysis operation: {operation}")
            return None

    async def _execute_groupby_aggregator(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """分组聚合分析"""
        
        group_columns = config.get("group_columns", config.get("groupby_columns", []))
        aggregations = config.get("aggregations", config.get("aggregation_dict", {}))
        filters = config.get("filters", {})
        
        logger.info("分组聚合分析",
                   group_columns=group_columns,
                   aggregations=aggregations,
                   filters=filters)

        if not group_columns:
            logger.warning("No groupby columns specified")
            return pd.DataFrame()
        
        # 应用过滤
        filtered_data = data.copy()
        for column, condition in filters.items():
            if column in filtered_data.columns:
                if isinstance(condition, dict):
                    if "min" in condition:
                        filtered_data = filtered_data[filtered_data[column] >= condition["min"]]
                    if "max" in condition:
                        filtered_data = filtered_data[filtered_data[column] <= condition["max"]]
                else:
                    filtered_data = filtered_data[filtered_data[column] == condition]
        
        # 如果没有指定聚合函数，使用默认函数
        if not aggregations:
            # 对数值列使用mean，对其他列使用first
            agg_dict = {}
            for col in filtered_data.columns:
                if col not in group_columns:
                    if pd.api.types.is_numeric_dtype(filtered_data[col]):
                        agg_dict[col] = "mean"
                    else:
                        agg_dict[col] = "first"
        else:
            agg_dict = aggregations
        
        try:
            # 执行分组聚合
            result = filtered_data.groupby(group_columns).agg(agg_dict).reset_index()
            
            # 记录分析统计
            if context:
                context.set_metadata("groupby_analysis", {
                    "group_columns": group_columns,
                    "original_rows": len(data),
                    "grouped_rows": len(result),
                    "num_groups": len(result),
                    "aggregation_functions": agg_dict
                })
            
            return result
            
        except Exception as e:
            logger.error("Groupby analysis failed", error=str(e))
            return pd.DataFrame()
    
    async def _execute_descriptive_stats(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """描述性统计分析"""
        
        columns = config.get("columns", data.columns.tolist())
        stats_to_compute = config.get("statistics", [
            "count", "mean", "std", "min", "max", "25%", "50%", "75%"
        ])
        include_non_numeric = config.get("include_non_numeric", True)
        
        logger.info("描述性统计分析",
                   columns=columns,
                   stats_to_compute=stats_to_compute,
                   include_non_numeric=include_non_numeric)

        # 选择数值列
        numeric_columns = data.select_dtypes(include=[np.number]).columns.tolist()
        if include_non_numeric:
            columns = [col for col in columns if col in data.columns]
        else:
            columns = [col for col in columns if col in numeric_columns]
        
        if not columns:
            logger.warning("No valid columns for descriptive analysis")
            return pd.DataFrame()
        
        # 计算描述性统计
        descriptive_stats = data[columns].describe(percentiles=[0.25, 0.5, 0.75])
        
        # 重新整理结果格式
        result_rows = []
        for stat in stats_to_compute:
            if stat in descriptive_stats.index:
                row = {"statistic": stat}
                for col in columns:
                    row[col] = descriptive_stats.loc[stat, col]
                result_rows.append(row)
        
        result = pd.DataFrame(result_rows)
        
        # 记录分析统计
        if context:
            context.set_metadata("descriptive_stats", {
                "columns_analyzed": columns,
                "statistics_computed": stats_to_compute,
                "data_shape": data.shape
            })
        
        return result
    
    async def _execute_correlation_analysis(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """相关性分析"""
        
        columns = config.get("columns", data.select_dtypes(include=[np.number]).columns.tolist())
        correlation_method = config.get("method", "pearson")  # pearson, spearman, kendall
        min_correlation = config.get("min_correlation", None)
        
        logger.info("相关性分析",
                   columns=columns,
                   correlation_method=correlation_method,
                   min_correlation=min_correlation)

        if len(columns) < 2:
            logger.warning("Need at least 2 columns for correlation analysis")
            return pd.DataFrame()
        
        # 计算相关性矩阵
        correlation_matrix = data[columns].corr(method=correlation_method)
        
        # 转换为长格式
        result_rows = []
        for i, col1 in enumerate(columns):
            for j, col2 in enumerate(columns):
                if i < j:  # 只取上三角
                    correlation = correlation_matrix.loc[col1, col2]
                    if not np.isnan(correlation):
                        if min_correlation is None or abs(correlation) >= min_correlation:
                            result_rows.append({
                                "variable1": col1,
                                "variable2": col2,
                                "correlation": correlation,
                                "abs_correlation": abs(correlation),
                                "strength": self._get_correlation_strength(correlation)
                            })
        
        result = pd.DataFrame(result_rows)
        
        # 记录分析统计
        if context:
            context.set_metadata("correlation_analysis", {
                "columns_analyzed": columns,
                "correlation_method": correlation_method,
                "total_correlations": len(result),
                "strong_correlations": len(result[result["abs_correlation"] >= 0.7])
            })
        
        return result
    
    async def _execute_trend_analysis(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """趋势分析"""
        
        date_column = config.get("date_column")
        value_column = config.get("value_column")
        trend_method = config.get("method", "linear_regression")  # linear_regression, moving_average
        groupby_column = config.get("groupby_column")
        
        logger.info("趋势分析",
                   date_column=date_column,
                   value_column=value_column,
                   trend_method=trend_method,
                   groupby_column=groupby_column)

        if not date_column or not value_column:
            logger.warning("Date column and value column are required for trend analysis")
            return pd.DataFrame()
        
        # 确保日期列是datetime类型
        if not pd.api.types.is_datetime64_any_dtype(data[date_column]):
            data = data.copy()
            data[date_column] = pd.to_datetime(data[date_column])
        
        result_rows = []
        
        # 按组分析（如果有）
        groups = [None] if not groupby_column else data[groupby_column].unique()
        
        for group in groups:
            if group is not None:
                group_data = data[data[groupby_column] == group].copy()
            else:
                group_data = data.copy()
            
            if len(group_data) < 2:
                continue
            
            # 按日期排序
            group_data = group_data.sort_values(date_column)
            
            if trend_method == "linear_regression":
                # 线性回归分析
                try:
                    x = pd.to_numeric(group_data[date_column]).astype(int)
                    y = group_data[value_column].values
                    
                    slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
                    
                    result_rows.append({
                        "group": group,
                        "slope": slope,
                        "intercept": intercept,
                        "r_squared": r_value ** 2,
                        "p_value": p_value,
                        "std_error": std_err,
                        "trend_direction": "increasing" if slope > 0 else "decreasing" if slope < 0 else "stable",
                        "trend_strength": self._get_trend_strength(abs(r_value))
                    })
                    
                except Exception as e:
                    logger.warning(f"Linear regression failed for group {group}: {e}")
            
            elif trend_method == "moving_average":
                # 移动平均分析
                window = config.get("window_size", 7)
                try:
                    ma_series = group_data[value_column].rolling(window=window).mean()
                    
                    # 计算趋势方向
                    first_ma = ma_series.dropna().iloc[0] if not ma_series.dropna().empty else None
                    last_ma = ma_series.dropna().iloc[-1] if not ma_series.dropna().empty else None
                    
                    if first_ma is not None and last_ma is not None:
                        change_percent = ((last_ma - first_ma) / first_ma) * 100
                        
                        result_rows.append({
                            "group": group,
                            "window_size": window,
                            "first_ma": first_ma,
                            "last_ma": last_ma,
                            "change_percent": change_percent,
                            "trend_direction": "increasing" if change_percent > 0 else "decreasing" if change_percent < 0 else "stable"
                        })
                        
                except Exception as e:
                    logger.warning(f"Moving average failed for group {group}: {e}")
        
        result = pd.DataFrame(result_rows)
        
        # 记录分析统计
        if context:
            context.set_metadata("trend_analysis", {
                "date_column": date_column,
                "value_column": value_column,
                "groupby_column": groupby_column,
                "trend_method": trend_method,
                "groups_analyzed": len(groups),
                "trends_detected": len(result)
            })
        
        return result
    
    async def _execute_statistical_tests(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """统计检验分析"""
        
        test_type = config.get("test_type", "ttest")
        group_column = config.get("group_column")
        value_column = config.get("value_column")
        groups = config.get("groups", [])
        
        logger.info("统计检验分析",
                   test_type=test_type,
                   group_column=group_column,
                   value_column=value_column,
                   groups=groups)

        if not group_column or not value_column:
            logger.warning("Group column and value column are required for statistical tests")
            return pd.DataFrame()
        
        result_rows = []
        
        try:
            if test_type == "ttest":
                # t检验
                if len(groups) != 2:
                    logger.warning("T-test requires exactly 2 groups")
                    return pd.DataFrame()
                
                group1_data = data[data[group_column] == groups[0]][value_column]
                group2_data = data[data[group_column] == groups[1]][value_column]
                
                if len(group1_data) == 0 or len(group2_data) == 0:
                    return pd.DataFrame()
                
                t_stat, p_value = stats.ttest_ind(group1_data, group2_data)
                
                result_rows.append({
                    "test_type": "t-test",
                    "group1": groups[0],
                    "group2": groups[1],
                    "group1_mean": group1_data.mean(),
                    "group2_mean": group2_data.mean(),
                    "t_statistic": t_stat,
                    "p_value": p_value,
                    "significant": p_value < 0.05,
                    "effect_size": abs(group1_data.mean() - group2_data.mean()) / np.sqrt(
                        ((len(group1_data) - 1) * group1_data.var() + (len(group2_data) - 1) * group2_data.var()) / 
                        (len(group1_data) + len(group2_data) - 2)
                    )
                })
            
            elif test_type == "anova":
                # 方差分析
                group_data = []
                group_names = []
                for group in groups:
                    group_subset = data[data[group_column] == group][value_column]
                    if len(group_subset) > 0:
                        group_data.append(group_subset)
                        group_names.append(group)
                
                if len(group_data) < 2:
                    logger.warning("ANOVA requires at least 2 groups")
                    return pd.DataFrame()
                
                f_stat, p_value = stats.f_oneway(*group_data)
                
                result_rows.append({
                    "test_type": "ANOVA",
                    "groups": group_names,
                    "f_statistic": f_stat,
                    "p_value": p_value,
                    "significant": p_value < 0.05
                })
            
            elif test_type == "chi_square":
                # 卡方检验
                contingency_table = pd.crosstab(data[group_column], data[value_column])
                chi2, p_value, dof, expected = stats.chi2_contingency(contingency_table)
                
                result_rows.append({
                    "test_type": "chi-square",
                    "contingency_table_shape": contingency_table.shape,
                    "chi2_statistic": chi2,
                    "p_value": p_value,
                    "degrees_of_freedom": dof,
                    "significant": p_value < 0.05
                })
        
        except Exception as e:
            logger.error("Statistical test failed", test_type=test_type, error=str(e))
        
        result = pd.DataFrame(result_rows)
        
        # 记录分析统计
        if context:
            context.set_metadata("statistical_tests", {
                "test_type": test_type,
                "group_column": group_column,
                "value_column": value_column,
                "tests_performed": len(result)
            })
        
        return result
    
    async def _execute_time_series_analysis(
        self,
        data: pd.DataFrame,
        config: Dict[str, Any],
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """时间序列分析"""
        
        date_column = config.get("date_column")
        value_column = config.get("value_column")
        group_column = config.get("group_column")
        frequency = config.get("frequency", "D")  # D=天, W=周, M=月
        
        logger.info("时间序列分析",
                   date_column=date_column,
                   value_column=value_column,
                   group_column=group_column,
                   frequency=frequency)

        if not date_column or not value_column:
            logger.warning("Date column and value column are required for time series analysis")
            return pd.DataFrame()
        
        # 确保日期列是datetime类型
        if not pd.api.types.is_datetime64_any_dtype(data[date_column]):
            data = data.copy()
            data[date_column] = pd.to_datetime(data[date_column])
        
        result_rows = []
        
        # 按组分析（如果有）
        groups = [None] if not group_column else data[group_column].unique()
        
        for group in groups:
            if group is not None:
                group_data = data[data[group_column] == group].copy()
            else:
                group_data = data.copy()
            
            if len(group_data) == 0:
                continue
            
            # 设置日期为索引
            group_data = group_data.set_index(date_column)
            
            # 重采样到指定频率
            resampled = group_data[value_column].resample(frequency).agg([
                "mean", "sum", "count", "std"
            ]).reset_index()
            
            # 添加趋势信息
            resampled["date"] = resampled[date_column]
            resampled["group"] = group if group is not None else "all"
            resampled["rolling_mean_7"] = resampled["mean"].rolling(window=7, min_periods=1).mean()
            resampled["rolling_std_7"] = resampled["std"].rolling(window=7, min_periods=1).mean()
            resampled["anomaly"] = abs(resampled["mean"] - resampled["rolling_mean_7"]) > (2 * resampled["rolling_std_7"])
            
            result_rows.extend(resampled.to_dict("records"))
        
        result = pd.DataFrame(result_rows)
        
        # 记录分析统计
        if context:
            context.set_metadata("time_series_analysis", {
                "date_column": date_column,
                "value_column": value_column,
                "group_column": group_column,
                "frequency": frequency,
                "groups_analyzed": len(groups),
                "total_records": len(result)
            })
        
        return result
    
    def _get_correlation_strength(self, correlation: float) -> str:
        """获取相关性强度描述"""
        abs_corr = abs(correlation)
        if abs_corr >= 0.9:
            return "very_strong"
        elif abs_corr >= 0.7:
            return "strong"
        elif abs_corr >= 0.5:
            return "moderate"
        elif abs_corr >= 0.3:
            return "weak"
        else:
            return "very_weak"
    
    def _get_trend_strength(self, r_value: float) -> str:
        """获取趋势强度描述"""
        abs_r = abs(r_value)
        if abs_r >= 0.8:
            return "very_strong"
        elif abs_r >= 0.6:
            return "strong"
        elif abs_r >= 0.4:
            return "moderate"
        elif abs_r >= 0.2:
            return "weak"
        else:
            return "very_weak"