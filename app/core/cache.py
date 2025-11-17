"""中间结果缓存机制"""

import pandas as pd
import pickle
import json
import hashlib
import structlog
from typing import Any, Dict, List, Optional, Union, Callable
from enum import Enum
from datetime import datetime, timedelta
from pathlib import Path
import aiofiles
import os
import shutil
from dataclasses import dataclass
import asyncio
import weakref

from app.core.performance import MemoryOptimizedDataFrame

logger = structlog.get_logger()


class CacheLevel(Enum):
    """缓存级别"""
    MEMORY = "memory"
    DISK = "disk"
    HYBRID = "hybrid"


class CacheStrategy(Enum):
    """缓存策略"""
    LRU = "lru"  # 最近最少使用
    LFU = "lfu"  # 最少使用频率
    FIFO = "fifo"  # 先进先出
    TTL = "ttl"  # 时间过期


@dataclass
class CacheEntry:
    """缓存条目"""
    key: str
    data: Any
    created_at: datetime
    last_accessed: datetime
    access_count: int
    size_bytes: int
    metadata: Dict[str, Any]
    ttl_seconds: Optional[int] = None


class CacheManager:
    """缓存管理器"""
    
    def __init__(
        self,
        cache_dir: str = "cache",
        max_memory_mb: int = 500,
        max_disk_mb: int = 2048,
        default_ttl_seconds: int = 3600,
        cache_strategy: CacheStrategy = CacheStrategy.LRU
    ):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        
        self.max_memory_bytes = max_memory_mb * 1024 * 1024
        self.max_disk_bytes = max_disk_mb * 1024 * 1024
        self.default_ttl_seconds = default_ttl_seconds
        self.cache_strategy = cache_strategy
        
        # 内存缓存
        self.memory_cache: Dict[str, CacheEntry] = {}
        self.memory_usage_bytes = 0
        
        # 磁盘缓存
        self.disk_cache: Dict[str, CacheEntry] = {}
        
        # 异步锁
        self.lock = asyncio.Lock()
        
        # 统计信息
        self.stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0,
            "total_accesses": 0
        }
        
        # 加载现有缓存
        self._load_existing_cache()
    
    def _generate_cache_key(self, data: Any, operation: str) -> str:
        """生成缓存键"""
        # 根据数据类型生成不同的键
        if isinstance(data, pd.DataFrame):
            # DataFrame使用列名和形状作为键的一部分
            key_data = {
                "columns": list(data.columns),
                "shape": data.shape,
                "operation": operation
            }
        else:
            key_data = {"data": str(data), "operation": operation}
        
        # 生成哈希
        key_string = json.dumps(key_data, sort_keys=True)
        key_hash = hashlib.md5(key_string.encode()).hexdigest()
        return f"{operation}_{key_hash[:16]}"
    
    def _calculate_size(self, data: Any) -> int:
        """计算数据大小"""
        if isinstance(data, pd.DataFrame):
            return data.memory_usage(deep=True).sum()
        else:
            return len(pickle.dumps(data))
    
    async def get(
        self, 
        cache_key: str, 
        operation: str
    ) -> Optional[Any]:
        """获取缓存数据"""
        async with self.lock:
            self.stats["total_accesses"] += 1
            
            # 先检查内存缓存
            if cache_key in self.memory_cache:
                entry = self.memory_cache[cache_key]
                
                # 检查TTL
                if self._is_expired(entry):
                    await self._remove_memory_entry(cache_key)
                    self.stats["misses"] += 1
                    return None
                
                # 更新访问统计
                entry.last_accessed = datetime.now()
                entry.access_count += 1
                
                self.stats["hits"] += 1
                logger.debug("Cache hit (memory)", cache_key=cache_key)
                return entry.data
            
            # 检查磁盘缓存
            disk_key = f"{cache_key}.pkl"
            disk_path = self.cache_dir / disk_key
            
            if disk_path.exists():
                try:
                    async with aiofiles.open(disk_path, 'rb') as f:
                        entry_data = await f.read()
                        entry = pickle.loads(entry_data)
                    
                    # 检查TTL
                    if self._is_expired(entry):
                        await self._remove_disk_entry(cache_key)
                        self.stats["misses"] += 1
                        return None
                    
                    # 移动到内存缓存
                    if self._can_fit_in_memory(entry):
                        await self._move_to_memory(cache_key, entry)
                        entry.last_accessed = datetime.now()
                        entry.access_count += 1
                        
                        self.stats["hits"] += 1
                        logger.debug("Cache hit (disk to memory)", cache_key=cache_key)
                        return entry.data
                    else:
                        # 留在磁盘，更新访问统计
                        entry.last_accessed = datetime.now()
                        entry.access_count += 1
                        
                        self.stats["hits"] += 1
                        logger.debug("Cache hit (disk)", cache_key=cache_key)
                        return entry.data
                
                except Exception as e:
                    logger.error("Failed to read from disk cache", cache_key=cache_key, error=str(e))
                    await self._remove_disk_entry(cache_key)
            
            self.stats["misses"] += 1
            return None
    
    async def set(
        self,
        cache_key: str,
        data: Any,
        operation: str,
        ttl_seconds: Optional[int] = None
    ) -> bool:
        """设置缓存数据"""
        if ttl_seconds is None:
            ttl_seconds = self.default_ttl_seconds
        
        # 创建缓存条目
        entry = CacheEntry(
            key=cache_key,
            data=data,
            created_at=datetime.now(),
            last_accessed=datetime.now(),
            access_count=1,
            size_bytes=self._calculate_size(data),
            metadata={"operation": operation},
            ttl_seconds=ttl_seconds
        )
        
        async with self.lock:
            # 尝试存储在内存中
            if self._can_fit_in_memory(entry):
                await self._store_in_memory(cache_key, entry)
            else:
                # 存储在磁盘中
                await self._store_on_disk(cache_key, entry)
            
            # 清理过期和超出限制的缓存
            await self._cleanup_cache()
            
            logger.debug("Data cached", cache_key=cache_key, size_mb=entry.size_bytes / (1024*1024))
            return True
    
    def _is_expired(self, entry: CacheEntry) -> bool:
        """检查缓存条目是否过期"""
        if entry.ttl_seconds is None:
            return False
        
        age = (datetime.now() - entry.created_at).total_seconds()
        return age > entry.ttl_seconds
    
    def _can_fit_in_memory(self, entry: CacheEntry) -> bool:
        """检查是否能放入内存缓存"""
        if self.memory_usage_bytes + entry.size_bytes > self.max_memory_bytes:
            return False
        return True
    
    async def _store_in_memory(self, cache_key: str, entry: CacheEntry):
        """存储到内存缓存"""
        self.memory_cache[cache_key] = entry
        self.memory_usage_bytes += entry.size_bytes
    
    async def _store_on_disk(self, cache_key: str, entry: CacheEntry):
        """存储到磁盘缓存"""
        disk_key = f"{cache_key}.pkl"
        disk_path = self.cache_dir / disk_key
        
        try:
            async with aiofiles.open(disk_path, 'wb') as f:
                await f.write(pickle.dumps(entry))
            
            self.disk_cache[cache_key] = entry
            
        except Exception as e:
            logger.error("Failed to store on disk cache", cache_key=cache_key, error=str(e))
    
    async def _move_to_memory(self, cache_key: str, entry: CacheEntry):
        """将磁盘缓存移动到内存"""
        if self._can_fit_in_memory(entry):
            await self._store_in_memory(cache_key, entry)
            await self._remove_disk_entry(cache_key)
    
    async def _remove_memory_entry(self, cache_key: str):
        """从内存缓存中移除条目"""
        if cache_key in self.memory_cache:
            entry = self.memory_cache[cache_key]
            self.memory_usage_bytes -= entry.size_bytes
            del self.memory_cache[cache_key]
    
    async def _remove_disk_entry(self, cache_key: str):
        """从磁盘缓存中移除条目"""
        if cache_key in self.disk_cache:
            del self.disk_cache[cache_key]
        
        disk_key = f"{cache_key}.pkl"
        disk_path = self.cache_dir / disk_key
        if disk_path.exists():
            disk_path.unlink()
    
    async def _cleanup_cache(self):
        """清理缓存"""
        # 清理过期的内存缓存
        expired_keys = [
            key for key, entry in self.memory_cache.items()
            if self._is_expired(entry)
        ]
        
        for key in expired_keys:
            await self._remove_memory_entry(key)
        
        # 如果内存使用超出限制，清理LRU条目
        while self.memory_usage_bytes > self.max_memory_bytes * 0.8:
            lru_key = self._get_lru_key()
            if lru_key:
                await self._remove_memory_entry(lru_key)
                self.stats["evictions"] += 1
            else:
                break
        
        # 清理过期的磁盘缓存
        expired_disk_keys = [
            key for key, entry in self.disk_cache.items()
            if self._is_expired(entry)
        ]
        
        for key in expired_disk_keys:
            await self._remove_disk_entry(key)
        
        # 清理磁盘缓存文件
        await self._cleanup_disk_files()
    
    def _get_lru_key(self) -> Optional[str]:
        """获取最近最少使用的键"""
        if not self.memory_cache:
            return None
        
        return min(
            self.memory_cache.keys(),
            key=lambda k: self.memory_cache[k].last_accessed
        )
    
    async def _cleanup_disk_files(self):
        """清理磁盘文件"""
        try:
            for file_path in self.cache_dir.glob("*.pkl"):
                try:
                    # 尝试读取文件，检查是否有效
                    async with aiofiles.open(file_path, 'rb') as f:
                        entry_data = await f.read()
                        entry = pickle.loads(entry_data)
                    
                    # 如果条目已过期或对应的键不在内存缓存中，删除文件
                    if (self._is_expired(entry) and 
                        entry.key not in self.memory_cache and
                        entry.key not in self.disk_cache):
                        file_path.unlink()
                
                except Exception:
                    # 文件损坏，删除
                    file_path.unlink()
        
        except Exception as e:
            logger.error("Disk cache cleanup failed", error=str(e))
    
    async def _load_existing_cache(self):
        """加载现有缓存"""
        try:
            for file_path in self.cache_dir.glob("*.pkl"):
                try:
                    async with aiofiles.open(file_path, 'rb') as f:
                        entry_data = await f.read()
                        entry = pickle.loads(entry_data)
                    
                    # 跳过过期的条目
                    if not self._is_expired(entry):
                        cache_key = file_path.stem
                        self.disk_cache[cache_key] = entry
                
                except Exception as e:
                    logger.warning("Failed to load cache entry", file=str(file_path), error=str(e))
                    file_path.unlink()  # 删除损坏的文件
        
        except Exception as e:
            logger.error("Failed to load existing cache", error=str(e))
    
    async def clear(self, level: CacheLevel = CacheLevel.HYBRID):
        """清空缓存"""
        async with self.lock:
            if level in [CacheLevel.MEMORY, CacheLevel.HYBRID]:
                self.memory_cache.clear()
                self.memory_usage_bytes = 0
            
            if level in [CacheLevel.DISK, CacheLevel.HYBRID]:
                for key in list(self.disk_cache.keys()):
                    await self._remove_disk_entry(key)
            
            logger.info("Cache cleared", level=level.value)
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        return {
            **self.stats,
            "memory_cache_size": len(self.memory_cache),
            "disk_cache_size": len(self.disk_cache),
            "memory_usage_mb": self.memory_usage_bytes / (1024 * 1024),
            "max_memory_mb": self.max_memory_bytes / (1024 * 1024),
            "hit_rate": (
                self.stats["hits"] / self.stats["total_accesses"] 
                if self.stats["total_accesses"] > 0 else 0
            )
        }
    
    async def preload(self, cache_keys: List[str]):
        """预加载缓存"""
        for cache_key in cache_keys:
            if cache_key in self.disk_cache and cache_key not in self.memory_cache:
                entry = self.disk_cache[cache_key]
                if self._can_fit_in_memory(entry):
                    await self._move_to_memory(cache_key, entry)


def cached_operation(
    cache_manager: CacheManager,
    operation_name: str,
    ttl_seconds: Optional[int] = None
):
    """缓存操作装饰器"""
    def decorator(func: Callable) -> Callable:
        async def wrapper(*args, **kwargs):
            # 生成缓存键
            cache_key = cache_manager._generate_cache_key(args[0] if args else kwargs, operation_name)
            
            # 尝试从缓存获取
            cached_result = await cache_manager.get(cache_key, operation_name)
            if cached_result is not None:
                return cached_result
            
            # 执行操作
            result = await func(*args, **kwargs)
            
            # 存储到缓存
            await cache_manager.set(cache_key, result, operation_name, ttl_seconds)
            
            return result
        
        return wrapper
    return decorator


# 全局缓存管理器实例
cache_manager = CacheManager()


# 缓存键生成器
class CacheKeyGenerator:
    """缓存键生成器"""
    
    @staticmethod
    def for_dataframe(df: pd.DataFrame, operation: str) -> str:
        """为DataFrame生成缓存键"""
        key_data = {
            "columns": list(df.columns),
            "shape": df.shape,
            "operation": operation,
            "sample_hash": hashlib.md5(df.head(100).to_csv().encode()).hexdigest()[:8]
        }
        key_string = json.dumps(key_data, sort_keys=True)
        return f"{operation}_{hashlib.md5(key_string.encode()).hexdigest()[:16]}"
    
    @staticmethod
    def for_query(query: str, params: Dict[str, Any]) -> str:
        """为查询生成缓存键"""
        key_data = {
            "query": query,
            "params": params
        }
        key_string = json.dumps(key_data, sort_keys=True)
        return f"query_{hashlib.md5(key_string.encode()).hexdigest()[:16]}"
    
    @staticmethod
    def for_aggregation(df: pd.DataFrame, groupby_cols: List[str], agg_dict: Dict[str, str]) -> str:
        """为聚合操作生成缓存键"""
        key_data = {
            "groupby_columns": groupby_cols,
            "aggregation_dict": agg_dict,
            "data_shape": df.shape,
            "columns": list(df.columns)
        }
        key_string = json.dumps(key_data, sort_keys=True)
        return f"agg_{hashlib.md5(key_string.encode()).hexdigest()[:16]}"