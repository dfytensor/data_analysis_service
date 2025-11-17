"""数据输入操作器 - 处理各种文件格式的数据读取"""

from typing import Any, Dict, List, Optional, Union
import pandas as pd
import structlog
from pathlib import Path
import asyncio
import aiofiles

from app.operators.base import BaseOperator

logger = structlog.get_logger()


class DataInputOperator(BaseOperator):
    """数据输入操作器"""
    
    def __init__(self):
        super().__init__()
        self.supported_subtypes = [
            "csv_reader", "excel_reader", "parquet_reader", 
            "json_reader", "file_reader"
        ]
    
    async def execute(
        self,
        parameters: Dict[str, Any],
        data: Optional[pd.DataFrame] = None,
        all_data: Optional[Dict[str, pd.DataFrame]] = None,
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行数据输入操作"""
        
        file_type = parameters.get("file_type", "csv")
        file_path = parameters.get("file_path")
        read_options = parameters.get("reading_options", {})
        
        if not file_path:
            raise ValueError("File path is required for data input")
        
        logger.info("开始执行数据输入操作", file_type=file_type, file_path=file_path)
        self.log_operation_start(f"reading {file_type} file", data_shape=None)
        
        # 根据文件类型调用对应的读取方法
        if file_type == "csv":
            return await self._execute_csv_reader(parameters, data, all_data, context)
        elif file_type == "excel":
            return await self._execute_excel_reader(parameters, data, all_data, context)
        elif file_type == "parquet":
            return await self._execute_parquet_reader(parameters, data, all_data, context)
        elif file_type == "json":
            return await self._execute_json_reader(parameters, data, all_data, context)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
    
    async def _execute_csv_reader(
        self,
        parameters: Dict[str, Any],
        data: Optional[pd.DataFrame] = None,
        all_data: Optional[Dict[str, pd.DataFrame]] = None,
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行CSV文件读取"""
        
        file_path = parameters["file_path"]
        read_options = parameters.get("reading_options", {})
        
        # 默认CSV读取选项
        default_options = {
            "sep": ",",
            "encoding": "utf-8",
            "header": 0,
            "index_col": None,
            "nrows": None,
            "chunksize": None
        }
        
        # 合并选项
        csv_options = {**default_options, **read_options}
        
        try:
            logger.info("开始读取CSV文件", file_path=file_path, options=csv_options)
            with self.memory_monitor("csv_reading"):
                # 读取CSV文件
                if csv_options.get("chunksize"):
                    # 分块读取大文件
                    chunks = []
                    for chunk in pd.read_csv(file_path, **csv_options):
                        chunks.append(chunk)
                    df = pd.concat(chunks, ignore_index=True)
                else:
                    df = pd.read_csv(file_path, **csv_options)
                
                self.log_operation_complete("csv_reading", df.shape)
                logger.info("成功读取CSV文件", file_path=file_path, shape=df.shape)
                
                # 记录数据信息
                if context:
                    context.set_metadata(f"csv_{file_path}_info", {
                        "rows": len(df),
                        "columns": len(df.columns),
                        "memory_usage": df.memory_usage(deep=True).sum()
                    })
                
                return df
                
        except Exception as e:
            logger.error("Failed to read CSV file", file_path=file_path, error=str(e))
            raise
    
    async def _execute_excel_reader(
        self,
        parameters: Dict[str, Any],
        data: Optional[pd.DataFrame] = None,
        all_data: Optional[Dict[str, pd.DataFrame]] = None,
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行Excel文件读取"""
        
        file_path = parameters["file_path"]
        read_options = parameters.get("reading_options", {})
        
        # 默认Excel读取选项
        default_options = {
            "sheet_name": 0,  # 读取第一个工作表
            "header": 0,
            "index_col": None,
            "nrows": None,
            "skiprows": None
        }
        
        # 合并选项
        excel_options = {**default_options, **read_options}
        
        try:
            logger.info("开始读取Excel文件", file_path=file_path, options=excel_options)
            with self.memory_monitor("excel_reading"):
                df = pd.read_excel(file_path, **excel_options)
                
                self.log_operation_complete("excel_reading", df.shape)
                logger.info("成功读取Excel文件", file_path=file_path, shape=df.shape)
                
                # 记录数据信息
                if context:
                    context.set_metadata(f"excel_{file_path}_info", {
                        "rows": len(df),
                        "columns": len(df.columns),
                        "sheet_name": excel_options.get("sheet_name", 0),
                        "memory_usage": df.memory_usage(deep=True).sum()
                    })
                
                return df
                
        except Exception as e:
            logger.error("Failed to read Excel file", file_path=file_path, error=str(e))
            raise
    
    async def _execute_parquet_reader(
        self,
        parameters: Dict[str, Any],
        data: Optional[pd.DataFrame] = None,
        all_data: Optional[Dict[str, pd.DataFrame]] = None,
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行Parquet文件读取"""
        
        file_path = parameters["file_path"]
        read_options = parameters.get("reading_options", {})
        
        try:
            logger.info("开始读取Parquet文件", file_path=file_path, options=read_options)
            with self.memory_monitor("parquet_reading"):
                df = pd.read_parquet(file_path, **read_options)
                
                self.log_operation_complete("parquet_reading", df.shape)
                logger.info("成功读取Parquet文件", file_path=file_path, shape=df.shape)
                
                # 记录数据信息
                if context:
                    context.set_metadata(f"parquet_{file_path}_info", {
                        "rows": len(df),
                        "columns": len(df.columns),
                        "memory_usage": df.memory_usage(deep=True).sum()
                    })
                
                return df
                
        except Exception as e:
            logger.error("Failed to read Parquet file", file_path=file_path, error=str(e))
            raise
    
    async def _execute_json_reader(
        self,
        parameters: Dict[str, Any],
        data: Optional[pd.DataFrame] = None,
        all_data: Optional[Dict[str, pd.DataFrame]] = None,
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """执行JSON文件读取"""
        
        file_path = parameters["file_path"]
        read_options = parameters.get("reading_options", {})
        
        # 默认JSON读取选项
        default_options = {
            "orient": "records",
            "lines": True
        }
        
        # 合并选项
        json_options = {**default_options, **read_options}
        
        try:
            logger.info("开始读取JSON文件", file_path=file_path, options=json_options)
            with self.memory_monitor("json_reading"):
                df = pd.read_json(file_path, **json_options)
                
                self.log_operation_complete("json_reading", df.shape)
                logger.info("成功读取JSON文件", file_path=file_path, shape=df.shape)
                
                # 记录数据信息
                if context:
                    context.set_metadata(f"json_{file_path}_info", {
                        "rows": len(df),
                        "columns": len(df.columns),
                        "orient": json_options.get("orient", "records"),
                        "memory_usage": df.memory_usage(deep=True).sum()
                    })
                
                return df
                
        except Exception as e:
            logger.error("Failed to read JSON file", file_path=file_path, error=str(e))
            raise
    
    async def _execute_file_reader(
        self,
        parameters: Dict[str, Any],
        data: Optional[pd.DataFrame] = None,
        all_data: Optional[Dict[str, pd.DataFrame]] = None,
        context: Optional[Any] = None
    ) -> pd.DataFrame:
        """通用文件读取器"""
        
        file_path = parameters["file_path"]
        file_extension = Path(file_path).suffix.lower()
        
        if file_extension == ".csv":
            return await self._execute_csv_reader(parameters, data, all_data, context)
        elif file_extension in [".xlsx", ".xls"]:
            return await self._execute_excel_reader(parameters, data, all_data, context)
        elif file_extension == ".parquet":
            return await self._execute_parquet_reader(parameters, data, all_data, context)
        elif file_extension == ".json":
            return await self._execute_json_reader(parameters, data, all_data, context)
        else:
            raise ValueError(f"Unsupported file extension: {file_extension}")
    
    async def read_multiple_files(
        self,
        file_configs: List[Dict[str, Any]],
        merge_strategy: str = "concat"
    ) -> pd.DataFrame:
        """读取多个文件并合并"""
        
        dataframes = []
        
        for config in file_configs:
            try:
                df = await self.execute(config)
                df["source_file"] = config["file_path"]  # 添加来源文件标识
                dataframes.append(df)
                
                logger.info("Successfully read file", file_path=config["file_path"])
                
            except Exception as e:
                logger.error("Failed to read file", file_path=config["file_path"], error=str(e))
                continue  # 跳过失败的文件，继续处理其他文件
        
        if not dataframes:
            raise ValueError("No files were successfully read")
        
        # 根据合并策略合并DataFrame
        if merge_strategy == "concat":
            result = pd.concat(dataframes, ignore_index=True)
        elif merge_strategy == "merge":
            # 假设所有DataFrame都有共同的键进行合并
            result = dataframes[0]
            for df in dataframes[1:]:
                result = result.merge(df, how="outer")
        else:
            raise ValueError(f"Unknown merge strategy: {merge_strategy}")
        
        logger.info(
            "Multiple files merged successfully",
            files_count=len(file_configs),
            final_shape=result.shape
        )
        
        return result
    
    async def read_file_async(self, file_path: str) -> str:
        """异步读取文件内容"""
        try:
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
                content = await f.read()
            return content
        except Exception as e:
            logger.error("Failed to read file asynchronously", file_path=file_path, error=str(e))
            raise
    
    def validate_file_path(self, file_path: str) -> bool:
        """验证文件路径"""
        path = Path(file_path)
        
        if not path.exists():
            logger.error("File does not exist", file_path=file_path)
            return False
        
        if not path.is_file():
            logger.error("Path is not a file", file_path=file_path)
            return False
        
        # 检查文件大小
        file_size = path.stat().st_size
        max_size = 100 * 1024 * 1024  # 100MB
        
        if file_size > max_size:
            logger.warning(
                "Large file detected, consider using chunksize",
                file_path=file_path,
                file_size_mb=file_size / 1024 / 1024
            )
        
        return True