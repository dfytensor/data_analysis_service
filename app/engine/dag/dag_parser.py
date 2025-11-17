"""DAG解析器 - 解析JSON配置并验证DAG结构"""

from typing import List, Dict, Any, Optional, Set
from pydantic import BaseModel, ValidationError, Field
from collections import defaultdict, deque
import structlog
from pathlib import Path

logger = structlog.get_logger()


class NodeConfig(BaseModel):
    """节点配置模型"""
    node_id: str = Field(..., description="节点ID")
    operator_type: str = Field(..., description="操作器类型")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="操作参数")
    upstream_task_ids: List[str] = Field(default_factory=list, description="上游节点ID列表")
    output_schema: Optional[Dict[str, Any]] = Field(default=None, description="输出数据模式")
    error_handling: Optional[Dict[str, Any]] = Field(default=None, description="错误处理配置")


class DAGConfig(BaseModel):
    """DAG配置模型"""
    dag_id: str = Field(..., description="DAG唯一标识符")
    version: str = Field(default="1.0", description="DAG版本")
    description: str = Field(default="", description="DAG描述")
    global_parameters: Dict[str, Any] = Field(default_factory=dict, description="全局参数")
    nodes: List[NodeConfig] = Field(..., description="节点列表")
    outputs: Optional[List[Dict[str, Any]]] = Field(default=None, description="输出配置")


class DAGParser:
    """DAG解析器"""
    
    def __init__(self):
        self.valid_operator_types = {
            # 数据输入输出
            "data_input", "data_output",
            # 数据处理
            "data_cleaning", "data_transformation", "data_analysis", 
            "data_merging", "time_series", "advanced_analysis",
            # 控制流
            "conditional_branch", "loop_processor"
        }
    
    def parse_config(self, config_data: Dict[str, Any]) -> DAGConfig:
        """解析DAG配置"""
        try:
            dag_config = DAGConfig(**config_data)
            logger.info("Successfully parsed DAG config", dag_id=dag_config.dag_id)
            return dag_config
        except ValidationError as e:
            logger.error("Failed to parse DAG config", error=str(e))
            raise ValueError(f"Invalid DAG configuration: {e}")
    
    def validate_dag_structure(self, dag_config: DAGConfig) -> bool:
        """验证DAG结构合法性"""
        try:
            # 1. 验证节点ID唯一性
            logger.info("Validating node ID uniqueness")
            if not self._validate_node_ids_unique(dag_config.nodes):
                logger.error("Node ID uniqueness validation failed")
                return False
            
            # 2. 验证依赖关系
            logger.info("Validating dependencies")
            if not self._validate_dependencies(dag_config.nodes):
                logger.error("Dependencies validation failed")
                return False
            
            # 3. 验证操作器类型
            logger.info("Validating operator types")
            if not self._validate_operator_types(dag_config.nodes):
                logger.error("Operator types validation failed")
                return False
            
            # 4. 验证DAG是否有环
            logger.info("Validating no cycles")
            if not self._validate_no_cycles(dag_config.nodes):
                logger.error("Cycle detection validation failed")
                return False
            
            # 5. 验证输入节点（没有上游依赖的节点）
            logger.info("Validating input nodes")
            if not self._validate_input_nodes(dag_config.nodes):
                logger.error("Input nodes validation failed")
                return False
            
            logger.info("DAG structure validation passed", dag_id=dag_config.dag_id)
            return True
            
        except Exception as e:
            logger.error("DAG validation failed", error=str(e))
            return False
    
    def _validate_node_ids_unique(self, nodes: List[NodeConfig]) -> bool:
        """验证节点ID唯一性"""
        node_ids = [node.node_id for node in nodes]
        if len(node_ids) != len(set(node_ids)):
            logger.error("Duplicate node IDs found", node_ids=node_ids)
            return False
        return True
    
    def _validate_dependencies(self, nodes: List[NodeConfig]) -> bool:
        """验证依赖关系"""
        node_ids = {node.node_id for node in nodes}
        all_upstream_ids = set()
        
        for node in nodes:
            upstream_ids = node.upstream_task_ids or []
            all_upstream_ids.update(upstream_ids)
            
            # 检查上游节点是否存在
            for upstream_id in upstream_ids:
                if upstream_id not in node_ids:
                    logger.error(
                        "Unknown upstream node reference",
                        node_id=node.node_id,
                        upstream_id=upstream_id
                    )
                    return False
        
        return True
    
    def _validate_operator_types(self, nodes: List[NodeConfig]) -> bool:
        """验证操作器类型"""
        for node in nodes:
            operator_type = node.operator_type
            if operator_type not in self.valid_operator_types:
                logger.error(
                    "Invalid operator type",
                    node_id=node.node_id,
                    operator_type=operator_type
                )
                return False
        return True
    
    def _validate_no_cycles(self, nodes: List[NodeConfig]) -> bool:
        """验证DAG无环（使用Kahn算法）"""
        # 构建图
        graph = defaultdict(list)
        in_degree = {node.node_id: 0 for node in nodes}
        
        for node in nodes:
            for upstream_id in node.upstream_task_ids or []:
                graph[upstream_id].append(node.node_id)
                in_degree[node.node_id] += 1
        
        # 拓扑排序
        queue = deque([node_id for node_id, degree in in_degree.items() if degree == 0])
        processed_count = 0
        
        while queue:
            current = queue.popleft()
            processed_count += 1
            
            for neighbor in graph[current]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)
        
        # 如果处理的节点数不等于总节点数，说明有环
        if processed_count != len(nodes):
            logger.error("DAG contains cycles")
            return False
        
        return True
    
    def _validate_input_nodes(self, nodes: List[NodeConfig]) -> bool:
        """验证至少有一个输入节点（没有上游依赖的节点）"""
        input_nodes = [node for node in nodes if not (node.upstream_task_ids or [])]
        if not input_nodes:
            logger.error("No input nodes found in DAG")
            return False
        return True
    
    def topological_sort(self, dag_config: DAGConfig) -> List[str]:
        """获取拓扑排序结果（执行顺序）"""
        nodes = dag_config.nodes
        graph = defaultdict(list)
        in_degree = {node.node_id: 0 for node in nodes}
        
        # 构建图和入度
        for node in nodes:
            for upstream_id in node.upstream_task_ids or []:
                graph[upstream_id].append(node.node_id)
                in_degree[node.node_id] += 1
        
        # 拓扑排序
        queue = deque([node_id for node_id, degree in in_degree.items() if degree == 0])
        sorted_order = []
        
        while queue:
            current = queue.popleft()
            sorted_order.append(current)
            
            for neighbor in graph[current]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)
        
        logger.info(
            "Topological sort completed",
            dag_id=dag_config.dag_id,
            execution_order=sorted_order
        )
        
        return sorted_order
    
    def get_node_config(self, dag_config: DAGConfig, node_id: str) -> Optional[NodeConfig]:
        """获取指定节点的配置"""
        for node in dag_config.nodes:
            if node.node_id == node_id:
                return node
        return None
    
    def get_executable_nodes(self, dag_config: DAGConfig, completed_nodes: Set[str]) -> List[str]:
        """获取可执行的节点（所有上游依赖都已完成的节点）"""
        executable = []
        
        for node in dag_config.nodes:
            node_id = node.node_id
            upstream_ids = node.upstream_task_ids or []
            
            # 检查所有上游依赖是否都已完成
            if all(upstream_id in completed_nodes for upstream_id in upstream_ids):
                if node_id not in completed_nodes:
                    executable.append(node_id)
        
        return executable