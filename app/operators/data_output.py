"""数据输出操作器 - 处理各种格式的数据输出"""

from typing import Any, Dict, List, Optional, Union
import pandas as pd
import structlog
from pathlib import Path
import asyncio
import aiofiles
import json

from app.operators.base import BaseOperator

logger = structlog.get_logger()


class DataOutputOperator(BaseOperator):
    """数据输出操作器"""
    
    def __init__(self):
        super().__init__()
        self.supported_subtypes = [
            "csv_writer", "excel_writer", "parquet_writer", 
            "json_writer", "file_writer"
        ]
    
    async def execute(
        self,
        parameters: Dict[str, Any],
        data: Optional[pd.DataFrame] = None,
        all_data: Optional[Dict[str, pd.DataFrame]] = None,
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行数据输出操作"""
        
        # Check if we have output operations (new format) or direct parameters (old format)
        output_operations = parameters.get("output_operations")
        
        if output_operations:
            # New format with output_operations array
            logger.info("开始执行数据输出操作", operations_count=len(output_operations))
            results = []
            
            for operation_config in output_operations:
                operation = operation_config.get("operation")
                if operation:
                    logger.info("执行输出子操作", operation=operation)
                    # Select the correct data source if specified
                    data_source = operation_config.get("data_source")
                    selected_data = data  # Default to the primary data
                    
                    # If data_source is specified and we have all_data, use it to select the data
                    if data_source and all_data and data_source in all_data:
                        selected_data = all_data[data_source]
                        logger.info("Using data from specific source", data_source=data_source)
                    elif data_source and all_data:
                        logger.warning("Specified data source not found, using primary data", data_source=data_source)
                    
                    result = await self._execute_output_operation(operation_config, selected_data, context)
                    results.append(result)
            
            # Return the first result or a summary
            return selected_data if selected_data is not None else pd.DataFrame()
        else:
            # Old format with direct parameters
            output_format = parameters.get("output_format", "csv")
            output_path = parameters.get("output_path")
            output_options = parameters.get("writing_options", {})
            
            if not output_path:
                raise ValueError("Output path is required for data output")
            
            # For the old format, if we don't have primary data but have all_data with one item, use it
            if not self.validate_data(data) and all_data and len(all_data) == 1:
                data = list(all_data.values())[0]
                logger.info("Using data from upstream node for output")
            
            if not self.validate_data(data):
                raise ValueError("No valid data provided for output")
            
            logger.info("开始执行数据输出操作", output_format=output_format, output_path=output_path)
            self.log_operation_start(f"writing {output_format} file", data_shape=data.shape)
            
            # 确保输出目录存在
            output_dir = Path(output_path).parent
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # 根据输出格式调用对应的写入方法
            if output_format == "csv":
                result = await self._execute_csv_writer(data, output_path, output_options, context)
            elif output_format == "excel":
                result = await self._execute_excel_writer(data, output_path, output_options, context)
            elif output_format == "parquet":
                result = await self._execute_parquet_writer(data, output_path, output_options, context)
            elif output_format == "json":
                result = await self._execute_json_writer(data, output_path, output_options, context)
            else:
                raise ValueError(f"Unsupported output format: {output_format}")
            
            self.log_operation_complete(f"{output_format}_writing", data.shape)
            logger.info("数据输出操作完成", output_path=output_path, rows=len(data), columns=len(data.columns))
            return data
    
    async def _execute_output_operation(
        self,
        operation_config: Dict[str, Any],
        data: pd.DataFrame,
        context: Optional[Any] = None
    ) -> Dict[str, Any]:
        """执行单个输出操作"""
        
        operation = operation_config.get("operation")
        output_path = operation_config.get("output_path")
        writing_options = operation_config.get("writing_options", {})
        
        # If we don't have output_path in the operation_config directly, check if it's nested
        # This handles cases where the parameters might be structured differently
        if not output_path:
            # Try to get it from the parameters directly
            output_path = operation_config.get("parameters", {}).get("output_path")
        
        if not output_path:
            raise ValueError("Output path is required for data output")
        
        # Validate that we have data to output
        if not self.validate_data(data):
            raise ValueError("No valid data provided for output")
        
        logger.info("开始执行输出子操作", operation=operation, output_path=output_path)
        
        # 确保输出目录存在
        output_dir = Path(output_path).parent
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # 根据操作类型调用对应的写入方法
        if operation in ["write_csv", "csv_writer"]:
            result = await self._execute_csv_writer(data, output_path, writing_options, context)
        elif operation in ["write_excel", "excel_writer"]:
            result = await self._execute_excel_writer(data, output_path, writing_options, context)
        elif operation in ["write_parquet", "parquet_writer"]:
            result = await self._execute_parquet_writer(data, output_path, writing_options, context)
        elif operation in ["write_json", "json_writer"]:
            result = await self._execute_json_writer(data, output_path, writing_options, context)
        else:
            raise ValueError(f"Unsupported output operation: {operation}")
        
        logger.info("输出子操作完成", operation=operation, output_path=output_path)
        return result
    
    async def _execute_csv_writer(
        self,
        data: pd.DataFrame,
        output_path: str,
        writing_options: Dict[str, Any],
        context: Optional[Any] = None
    ) -> Dict[str, Any]:
        """执行CSV文件写入"""
        logger.debug("Starting CSV writing", output_path=output_path)
        
        # 默认CSV写入选项
        default_options = {
            "index": False,
            "encoding": "utf-8-sig",  # 使用 utf-8-sig 编码以正确处理中文字符
            "sep": ",",
            "na_rep": "",
            "float_format": None,
            "chunksize": None
        }
        
        # 合并选项
        csv_options = {**default_options, **writing_options}
        
        logger.info("执行CSV文件写入", output_path=output_path, options=csv_options)
        
        try:
            with self.memory_monitor("csv_writing"):
                # 处理大数据集的分块写入
                if csv_options.get("chunksize"):
                    # 分块写入
                    await self._write_csv_chunks(data, output_path, csv_options)
                else:
                    # 一次性写入
                    data.to_csv(output_path, **csv_options)
                
                # 记录输出信息
                output_info = {
                    "file_path": output_path,
                    "rows": len(data),
                    "columns": len(data.columns),
                    "file_size": Path(output_path).stat().st_size if Path(output_path).exists() else 0
                }
                
                if context:
                    context.set_metadata("csv_output_info", output_info)
                
                logger.info("成功写入CSV文件", output_path=output_path, rows=len(data), columns=len(data.columns))
                return output_info
                
        except Exception as e:
            logger.error("Failed to write CSV file", output_path=output_path, error=str(e))
            raise

    async def _execute_excel_writer(
        self,
        data: pd.DataFrame,
        output_path: str,
        writing_options: Dict[str, Any],
        context: Optional[Any] = None
    ) -> Dict[str, Any]:
        """执行Excel文件写入"""
        
        # 默认Excel写入选项
        default_options = {
            "index": False,
            "sheet_name": "Sheet1",
            "engine": "openpyxl",
            "float_format": None,
            "index_label": None
        }
        
        # 合并选项
        excel_options = {**default_options, **writing_options}
        
        logger.info("执行Excel文件写入", output_path=output_path, options=excel_options)
        
        try:
            with self.memory_monitor("excel_writing"):
                # 处理多个工作表
                if isinstance(excel_options.get("sheet_name"), list):
                    # 多个工作表的情况
                    sheets_data = writing_options.get("sheets_data", {})
                    if not sheets_data:
                        sheets_data = {"Sheet1": data}
                    
                    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
                        for sheet_name, sheet_data in sheets_data.items():
                            sheet_data.to_excel(
                                writer, 
                                sheet_name=sheet_name, 
                                index=excel_options.get("index", False)
                            )
                else:
                    # 单个工作表
                    data.to_excel(output_path, **excel_options)
                
                # 记录输出信息
                output_info = {
                    "file_path": output_path,
                    "rows": len(data),
                    "columns": len(data.columns),
                    "sheet_name": excel_options.get("sheet_name", "Sheet1"),
                    "file_size": Path(output_path).stat().st_size if Path(output_path).exists() else 0
                }
                
                if context:
                    context.set_metadata("excel_output_info", output_info)
                
                logger.info("成功写入Excel文件", output_path=output_path, rows=len(data), columns=len(data.columns))
                return output_info
                
        except Exception as e:
            logger.error("Failed to write Excel file", output_path=output_path, error=str(e))
            raise

    async def _execute_parquet_writer(
        self,
        data: pd.DataFrame,
        output_path: str,
        writing_options: Dict[str, Any],
        context: Optional[Any] = None
    ) -> Dict[str, Any]:
        """执行Parquet文件写入"""
        
        # 默认Parquet写入选项
        default_options = {
            "index": False,
            "compression": "snappy"
        }
        
        # 合并选项
        parquet_options = {**default_options, **writing_options}
        
        logger.info("执行Parquet文件写入", output_path=output_path, options=parquet_options)
        
        try:
            with self.memory_monitor("parquet_writing"):
                data.to_parquet(output_path, **parquet_options)
                
                # 记录输出信息
                output_info = {
                    "file_path": output_path,
                    "rows": len(data),
                    "columns": len(data.columns),
                    "compression": parquet_options.get("compression", "snappy"),
                    "file_size": Path(output_path).stat().st_size if Path(output_path).exists() else 0
                }
                
                if context:
                    context.set_metadata("parquet_output_info", output_info)
                
                logger.info("成功写入Parquet文件", output_path=output_path, rows=len(data), columns=len(data.columns))
                return output_info
                
        except Exception as e:
            logger.error("Failed to write Parquet file", output_path=output_path, error=str(e))
            raise

    async def _execute_json_writer(
        self,
        data: pd.DataFrame,
        output_path: str,
        writing_options: Dict[str, Any],
        context: Optional[Any] = None
    ) -> Dict[str, Any]:
        """执行JSON文件写入"""
        
        # 默认JSON写入选项
        default_options = {
            "orient": "records",
            "lines": True,
            "indent": None,
            "force_ascii": False
        }
        
        # 合并选项
        json_options = {**default_options, **writing_options}
        
        logger.info("执行JSON文件写入", output_path=output_path, options=json_options)
        
        try:
            with self.memory_monitor("json_writing"):
                # 如果orient是"records"且lines=True，分批写入大文件
                if json_options.get("orient") == "records" and json_options.get("lines", True):
                    await self._write_json_lines(data, output_path, json_options)
                else:
                    # 标准JSON写入
                    data.to_json(output_path, **json_options)
                
                # 记录输出信息
                output_info = {
                    "file_path": output_path,
                    "rows": len(data),
                    "columns": len(data.columns),
                    "orient": json_options.get("orient", "records"),
                    "file_size": Path(output_path).stat().st_size if Path(output_path).exists() else 0
                }
                
                if context:
                    context.set_metadata("json_output_info", output_info)
                
                logger.info("成功写入JSON文件", output_path=output_path, rows=len(data), columns=len(data.columns))
                return output_info
                
        except Exception as e:
            logger.error("Failed to write JSON file", output_path=output_path, error=str(e))
            raise

    async def _write_csv_chunks(self, data: pd.DataFrame, output_path: str, csv_options: Dict[str, Any]):
        """分块写入CSV文件"""
        chunksize = csv_options.pop("chunksize")
        
        # 首先写入头部
        first_chunk = True
        for chunk_start in range(0, len(data), chunksize):
            chunk = data.iloc[chunk_start:chunk_start + chunksize]
            
            mode = 'w' if first_chunk else 'a'
            header = first_chunk and not csv_options.get("index", False)
            
            chunk.to_csv(output_path, mode=mode, header=header, **csv_options)
            first_chunk = False

    async def _write_json_lines(self, data: pd.DataFrame, output_path: str, json_options: Dict[str, Any]):
        """逐行写入JSON文件"""
        chunk_size = 1000  # 1000行一批
        
        first_chunk = True
        for chunk_start in range(0, len(data), chunk_size):
            chunk = data.iloc[chunk_start:chunk_start + chunk_size]
            
            # 生成JSON字符串
            json_str = chunk.to_json(orient="records", lines=True, **json_options)
            
            # 异步写入
            mode = 'w' if first_chunk else 'a'
            async with aiofiles.open(output_path, mode, encoding='utf-8') as f:
                await f.write(json_str)
            
            first_chunk = False
    
    async def write_multiple_outputs(
        self,
        data_mappings: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """输出多个文件"""
        
        results = []
        
        for mapping in data_mappings:
            try:
                result = await self.execute(mapping)
                results.append(result)
                
                logger.info("Successfully wrote file", output_path=mapping.get("output_path"))
                
            except Exception as e:
                logger.error("Failed to write file", output_path=mapping.get("output_path"), error=str(e))
                results.append({"error": str(e), "output_path": mapping.get("output_path")})
        
        return results
    
    def create_output_summary(
        self,
        output_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """创建输出摘要"""
        
        successful_outputs = [r for r in output_results if "error" not in r]
        failed_outputs = [r for r in output_results if "error" in r]
        
        summary = {
            "total_outputs": len(output_results),
            "successful": len(successful_outputs),
            "failed": len(failed_outputs),
            "total_rows": sum(r.get("rows", 0) for r in successful_outputs),
            "total_file_size": sum(r.get("file_size", 0) for r in successful_outputs),
            "successful_files": [r.get("file_path") for r in successful_outputs],
            "failed_files": [r.get("output_path") for r in failed_outputs]
        }
        
        return summary
    
    def validate_output_path(self, output_path: str, overwrite: bool = False) -> bool:
        """验证输出路径"""
        path = Path(output_path)
        
        # 检查父目录是否存在
        if not path.parent.exists():
            logger.error("Output directory does not exist", directory=str(path.parent))
            return False
        
        # 检查文件是否已存在
        if path.exists() and not overwrite:
            logger.warning("Output file already exists", file_path=output_path)
            return False
        
        return True