"""结果管理器 - 管理中间结果和数据传递"""

from typing import Any, Dict, List, Optional, Union
import pandas as pd
import json
import pickle
from pathlib import Path
import structlog
from datetime import datetime
from enum import Enum
import tempfile
import shutil
import hashlib

from app.engine.executor.node_executor import ExecutionContext

logger = structlog.get_logger()


class ResultType(Enum):
    """结果类型"""
    DATAFRAME = "dataframe"
    METADATA = "metadata"
    VARIABLE = "variable"
    FILE_PATH = "file_path"
    ERROR = "error"


class ResultItem:
    """结果项"""
    
    def __init__(
        self,
        result_id: str,
        result_type: ResultType,
        data: Any,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.result_id = result_id
        self.result_type = result_type
        self.data = data
        self.metadata = metadata or {}
        self.created_at = datetime.now()
        self.size_bytes = self._calculate_size()
    
    def _calculate_size(self) -> int:
        """计算结果大小"""
        if isinstance(self.data, pd.DataFrame):
            return self.data.memory_usage(deep=True).sum()
        elif isinstance(self.data, (str, int, float, bool)):
            return len(str(self.data).encode('utf-8'))
        elif isinstance(self.data, dict):
            return len(json.dumps(self.data).encode('utf-8'))
        else:
            return len(pickle.dumps(self.data))
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "result_id": self.result_id,
            "result_type": self.result_type.value,
            "created_at": self.created_at.isoformat(),
            "size_bytes": self.size_bytes,
            "metadata": self.metadata
        }


class ResultManager:
    """结果管理器"""
    
    def __init__(self, cache_dir: str = "cache", max_cache_size_mb: int = 1000):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.max_cache_size = max_cache_size_mb * 1024 * 1024  # 转换为字节
        
        self.results: Dict[str, ResultItem] = {}
        self.context_cache: Dict[str, ExecutionContext] = {}
        self.current_size = 0
        
        # 加载现有缓存
        self._load_cache()
        
        logger.info("Result manager initialized", cache_dir=str(self.cache_dir))
    
    def store_result(
        self,
        result_id: str,
        data: Any,
        result_type: ResultType = ResultType.DATAFRAME,
        metadata: Optional[Dict[str, Any]] = None,
        persist: bool = True
    ) -> str:
        """存储结果"""
        
        # 生成结果ID（如果需要）
        if not result_id:
            result_id = self._generate_result_id(data, result_type)
        
        result_item = ResultItem(
            result_id=result_id,
            result_type=result_type,
            data=data,
            metadata=metadata
        )
        
        # 检查缓存大小限制
        if self.current_size + result_item.size_bytes > self.max_cache_size:
            self._cleanup_cache(max_bytes=self.max_cache_size - result_item.size_bytes)
        
        # 存储结果
        self.results[result_id] = result_item
        self.current_size += result_item.size_bytes
        
        # 持久化（如果需要）
        if persist:
            self._persist_result(result_id, result_item)
        
        logger.info(
            "Result stored",
            result_id=result_id,
            result_type=result_type.value,
            size_bytes=result_item.size_bytes
        )
        
        return result_id
    
    def get_result(self, result_id: str) -> Optional[ResultItem]:
        """获取结果"""
        return self.results.get(result_id)
    
    def get_data(self, result_id: str) -> Optional[Any]:
        """获取数据"""
        result_item = self.get_result(result_id)
        return result_item.data if result_item else None
    
    def get_dataframe(self, result_id: str) -> Optional[pd.DataFrame]:
        """获取DataFrame数据"""
        data = self.get_data(result_id)
        return data if isinstance(data, pd.DataFrame) else None
    
    def get_metadata(self, result_id: str) -> Optional[Dict[str, Any]]:
        """获取元数据"""
        result_item = self.get_result(result_id)
        return result_item.metadata if result_item else None
    
    def delete_result(self, result_id: str) -> bool:
        """删除结果"""
        if result_id in self.results:
            result_item = self.results[result_id]
            self.current_size -= result_item.size_bytes
            del self.results[result_id]
            
            # 删除持久化文件
            self._delete_persisted_result(result_id)
            
            logger.info("Result deleted", result_id=result_id)
            return True
        
        return False
    
    def list_results(self) -> List[Dict[str, Any]]:
        """列出所有结果"""
        return [item.to_dict() for item in self.results.values()]
    
    def search_results(
        self,
        result_type: Optional[ResultType] = None,
        metadata_filter: Optional[Dict[str, Any]] = None
    ) -> List[str]:
        """搜索结果"""
        matching_ids = []
        
        for result_id, item in self.results.items():
            # 类型过滤
            if result_type and item.result_type != result_type:
                continue
            
            # 元数据过滤
            if metadata_filter:
                if not all(
                    item.metadata.get(key) == value
                    for key, value in metadata_filter.items()
                ):
                    continue
            
            matching_ids.append(result_id)
        
        return matching_ids
    
    def store_execution_context(
        self,
        context_id: str,
        context: ExecutionContext,
        result_id_prefix: str = "ctx"
    ) -> List[str]:
        """存储执行上下文"""
        result_ids = []
        
        # 存储数据
        for key, data in context.data_store.items():
            result_id = f"{result_id_prefix}_{key}_{context_id}"
            result_id = self.store_result(
                result_id=result_id,
                data=data,
                result_type=ResultType.DATAFRAME,
                metadata={"context_id": context_id, "key": key}
            )
            result_ids.append(result_id)
        
        # 存储元数据
        for key, metadata in context.metadata.items():
            result_id = f"{result_id_prefix}_metadata_{key}_{context_id}"
            result_id = self.store_result(
                result_id=result_id,
                data=metadata,
                result_type=ResultType.METADATA,
                metadata={"context_id": context_id, "key": key}
            )
            result_ids.append(result_id)
        
        # 存储变量
        for key, variable in context.variable_store.items():
            result_id = f"{result_id_prefix}_var_{key}_{context_id}"
            result_id = self.store_result(
                result_id=result_id,
                data=variable,
                result_type=ResultType.VARIABLE,
                metadata={"context_id": context_id, "key": key}
            )
            result_ids.append(result_id)
        
        # 缓存上下文
        self.context_cache[context_id] = context
        
        logger.info(
            "Execution context stored",
            context_id=context_id,
            stored_items=len(result_ids)
        )
        
        return result_ids
    
    def restore_execution_context(self, context_id: str) -> Optional[ExecutionContext]:
        """恢复执行上下文"""
        if context_id in self.context_cache:
            return self.context_cache[context_id]
        
        # 从持久化存储中恢复
        context = ExecutionContext()
        
        # 恢复数据
        data_result_ids = self.search_results(
            metadata_filter={"context_id": context_id}
        )
        
        for result_id in data_result_ids:
            item = self.get_result(result_id)
            if item:
                key = item.metadata.get("key")
                if key:
                    if item.result_type == ResultType.DATAFRAME:
                        context.set_data(key, item.data)
                    elif item.result_type == ResultType.METADATA:
                        context.set_metadata(key, item.data)
                    elif item.result_type == ResultType.VARIABLE:
                        context.set_variable(key, item.data)
        
        # 缓存恢复的上下文
        self.context_cache[context_id] = context
        
        logger.info("Execution context restored", context_id=context_id)
        return context
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        result_type_stats = {}
        for result_type in ResultType:
            count = sum(1 for item in self.results.values() 
                       if item.result_type == result_type)
            if count > 0:
                result_type_stats[result_type.value] = {
                    "count": count,
                    "total_size": sum(
                        item.size_bytes for item in self.results.values()
                        if item.result_type == result_type
                    )
                }
        
        return {
            "total_results": len(self.results),
            "total_size_bytes": self.current_size,
            "max_size_bytes": self.max_cache_size,
            "usage_percentage": (self.current_size / self.max_cache_size) * 100,
            "context_cache_size": len(self.context_cache),
            "result_type_stats": result_type_stats
        }
    
    def cleanup(self, max_age_hours: int = 24):
        """清理过期结果"""
        current_time = datetime.now()
        expired_results = []
        
        for result_id, item in self.results.items():
            age_hours = (current_time - item.created_at).total_seconds() / 3600
            if age_hours > max_age_hours:
                expired_results.append(result_id)
        
        for result_id in expired_results:
            self.delete_result(result_id)
        
        logger.info("Cleanup completed", cleaned_results=len(expired_results))
        return len(expired_results)
    
    def _generate_result_id(self, data: Any, result_type: ResultType) -> str:
        """生成结果ID"""
        # 创建数据的哈希值
        if isinstance(data, pd.DataFrame):
            data_str = data.to_csv()
        elif isinstance(data, dict):
            data_str = json.dumps(data, sort_keys=True)
        else:
            data_str = str(data)
        
        hash_value = hashlib.md5(data_str.encode('utf-8')).hexdigest()[:8]
        return f"{result_type.value}_{hash_value}_{int(datetime.now().timestamp())}"
    
    def _persist_result(self, result_id: str, result_item: ResultItem):
        """持久化结果到磁盘"""
        result_dir = self.cache_dir / result_id
        result_dir.mkdir(exist_ok=True)
        
        # 保存结果数据
        if result_item.result_type == ResultType.DATAFRAME:
            if isinstance(result_item.data, pd.DataFrame):
                file_path = result_dir / "data.parquet"
                result_item.data.to_parquet(file_path, index=False)
            else:
                file_path = result_dir / "data.pkl"
                with open(file_path, 'wb') as f:
                    pickle.dump(result_item.data, f)
        else:
            file_path = result_dir / "data.pkl"
            with open(file_path, 'wb') as f:
                pickle.dump(result_item.data, f)
        
        # 保存元数据
        metadata_path = result_dir / "metadata.json"
        with open(metadata_path, 'w') as f:
            json.dump(result_item.metadata, f)
        
        # 保存信息
        info_path = result_dir / "info.json"
        with open(info_path, 'w') as f:
            json.dump({
                "result_id": result_item.result_id,
                "result_type": result_item.result_type.value,
                "created_at": result_item.created_at.isoformat(),
                "size_bytes": result_item.size_bytes
            }, f)
    
    def _delete_persisted_result(self, result_id: str):
        """删除持久化的结果"""
        result_dir = self.cache_dir / result_id
        if result_dir.exists():
            shutil.rmtree(result_dir)
    
    def _load_cache(self):
        """加载现有缓存"""
        if not self.cache_dir.exists():
            return
        
        for result_dir in self.cache_dir.iterdir():
            if result_dir.is_dir():
                try:
                    # 加载信息
                    info_path = result_dir / "info.json"
                    if info_path.exists():
                        with open(info_path, 'r') as f:
                            info = json.load(f)
                        
                        result_id = info["result_id"]
                        result_type = ResultType(info["result_type"])
                        
                        # 加载数据
                        data_file = result_dir / "data.parquet"
                        if data_file.exists() and result_type == ResultType.DATAFRAME:
                            data = pd.read_parquet(data_file)
                        else:
                            data_file = result_dir / "data.pkl"
                            if data_file.exists():
                                with open(data_file, 'rb') as f:
                                    data = pickle.load(f)
                            else:
                                continue
                        
                        # 加载元数据
                        metadata = {}
                        metadata_path = result_dir / "metadata.json"
                        if metadata_path.exists():
                            with open(metadata_path, 'r') as f:
                                metadata = json.load(f)
                        
                        # 创建结果项
                        result_item = ResultItem(
                            result_id=result_id,
                            result_type=result_type,
                            data=data,
                            metadata=metadata
                        )
                        result_item.created_at = datetime.fromisoformat(info["created_at"])
                        
                        self.results[result_id] = result_item
                        self.current_size += result_item.size_bytes
                        
                except Exception as e:
                    logger.warning("Failed to load cached result", 
                                 result_dir=str(result_dir), error=str(e))
    
    def _cleanup_cache(self, max_bytes: int):
        """清理缓存以释放空间"""
        # 按大小排序，删除最大的结果
        sorted_results = sorted(
            self.results.items(),
            key=lambda x: x[1].size_bytes,
            reverse=True
        )
        
        for result_id, result_item in sorted_results:
            if self.current_size <= max_bytes:
                break
            
            self.delete_result(result_id)
            
            logger.debug("Cache cleanup: removed result", 
                        result_id=result_id, 
                        size_bytes=result_item.size_bytes)