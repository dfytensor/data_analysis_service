"""配置验证API端点"""

from fastapi import APIRouter
import structlog
from typing import List, Dict, Any

from app.schemas import (
    DAGConfig, OperatorTemplate, ConfigValidationResponse, 
    ValidationError
)
from app.engine.dag.dag_parser import DAGParser

logger = structlog.get_logger()
router = APIRouter()

# 初始化DAG解析器
dag_parser = DAGParser()

# 预定义的操作器模板
OPERATOR_TEMPLATES = [
    {
        "operator_type": "data_input",
        "template_name": "CSV Reader",
        "description": "读取CSV文件数据",
        "parameters": {
            "file_type": "csv",
            "file_path": "data.csv",
            "reading_options": {
                "sep": ",",
                "encoding": "utf-8",
                "header": 0
            }
        },
        "example_config": {
            "node_id": "load_csv",
            "operator_type": "data_input",
            "parameters": {
                "file_type": "csv",
                "file_path": "sales_data.csv",
                "reading_options": {
                    "sep": ",",
                    "encoding": "utf-8"
                }
            }
        }
    },
    {
        "operator_type": "data_cleaning",
        "template_name": "Data Cleaner",
        "description": "清洗数据，处理缺失值和重复项",
        "parameters": {
            "cleaning_operations": [
                {
                    "operation": "handle_missing",
                    "strategy": "fill",
                    "fill_value": 0
                },
                {
                    "operation": "remove_duplicates",
                    "subset": ["id"],
                    "keep": "first"
                }
            ]
        },
        "example_config": {
            "node_id": "clean_data",
            "operator_type": "data_cleaning",
            "parameters": {
                "cleaning_operations": [
                    {
                        "operation": "handle_missing",
                        "strategy": "mean",
                        "columns": ["price", "quantity"]
                    }
                ]
            },
            "upstream_task_ids": ["load_csv"]
        }
    },
    {
        "operator_type": "data_output",
        "template_name": "CSV Writer",
        "description": "输出数据到CSV文件",
        "parameters": {
            "output_format": "csv",
            "output_path": "output/cleaned_data.csv",
            "writing_options": {
                "index": False,
                "encoding": "utf-8"
            }
        },
        "example_config": {
            "node_id": "save_results",
            "operator_type": "data_output",
            "parameters": {
                "output_format": "csv",
                "output_path": "output/analysis_results.csv",
                "writing_options": {
                    "index": False
                }
            },
            "upstream_task_ids": ["clean_data"]
        }
    }
]


@router.post("/dag", response_model=ConfigValidationResponse)
async def validate_dag_config(dag_config: DAGConfig):
    """验证DAG配置"""
    try:
        errors = []
        warnings = []
        suggestions = []
        
        # 验证DAG结构
        if not dag_parser.validate_dag_structure(dag_config.dict()):
            errors.append(ValidationError(
                field="dag_structure",
                message="DAG structure validation failed",
                value=None
            ))
        
        # 验证节点配置
        node_ids = [node.node_id for node in dag_config.nodes]
        if len(node_ids) != len(set(node_ids)):
            errors.append(ValidationError(
                field="nodes",
                message="Duplicate node IDs found",
                value=node_ids
            ))
        
        # 验证依赖关系
        for node in dag_config.nodes:
            for upstream_id in node.upstream_task_ids:
                if upstream_id not in node_ids:
                    errors.append(ValidationError(
                        field=f"node.{node.node_id}.upstream_task_ids",
                        message=f"Referenced upstream node '{upstream_id}' not found",
                        value=upstream_id
                    ))
        
        # 检查操作器类型
        for node in dag_config.nodes:
            if node.operator_type not in dag_parser.valid_operator_types:
                warnings.append(f"Unknown operator type: {node.operator_type}")
        
        # 提供建议
        if len(dag_config.nodes) > 10:
            suggestions.append("Consider breaking large DAG into smaller components")
        
        if any(node.operator_type == "data_input" for node in dag_config.nodes):
            suggestions.append("Ensure input file paths are accessible")
        
        if any(node.operator_type == "data_output" for node in dag_config.nodes):
            suggestions.append("Ensure output directory exists and is writable")
        
        return ConfigValidationResponse(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            suggestions=suggestions
        )
        
    except Exception as e:
        logger.error("DAG validation failed", error=str(e))
        return ConfigValidationResponse(
            valid=False,
            errors=[ValidationError(
                field="general",
                message=f"Validation error: {str(e)}",
                value=None
            )],
            warnings=[],
            suggestions=[]
        )


@router.get("/operators", response_model=List[OperatorTemplate])
async def get_operator_templates():
    """获取操作器模板"""
    return [OperatorTemplate(**template) for template in OPERATOR_TEMPLATES]


@router.get("/operators/{operator_type}")
async def get_operator_template(operator_type: str):
    """获取特定操作器模板"""
    for template in OPERATOR_TEMPLATES:
        if template["operator_type"] == operator_type:
            return OperatorTemplate(**template)
    
    return {"error": f"Operator type '{operator_type}' not found"}


@router.post("/node")
async def validate_node_config(
    node_config: Dict[str, Any],
    upstream_nodes: List[str] = []
):
    """验证节点配置"""
    try:
        errors = []
        warnings = []
        
        # 验证必需字段
        required_fields = ["node_id", "operator_type", "parameters"]
        for field in required_fields:
            if field not in node_config:
                errors.append(f"Missing required field: {field}")
        
        # 验证node_id
        if "node_id" in node_config:
            if not node_config["node_id"] or not isinstance(node_config["node_id"], str):
                errors.append("node_id must be a non-empty string")
        
        # 验证operator_type
        if "operator_type" in node_config:
            if node_config["operator_type"] not in ["data_input", "data_output", "data_cleaning", "data_transformation", "data_analysis", "data_merging"]:
                warnings.append(f"Unknown operator type: {node_config['operator_type']}")
        
        # 验证参数
        if "parameters" in node_config and not isinstance(node_config["parameters"], dict):
            errors.append("parameters must be a dictionary")
        
        # 验证上游依赖
        if "upstream_task_ids" in node_config:
            if not isinstance(node_config["upstream_task_ids"], list):
                errors.append("upstream_task_ids must be a list")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "recommendations": [
                "Ensure node_id is unique within the DAG",
                "Check that operator_type is supported",
                "Verify that all required parameters are provided"
            ]
        }
        
    except Exception as e:
        return {
            "valid": False,
            "errors": [f"Validation error: {str(e)}"],
            "warnings": [],
            "recommendations": []
        }


@router.get("/examples/basic-etl")
async def get_basic_etl_example():
    """获取基础ETL示例"""
    example = {
        "dag_id": "basic_etl_example",
        "description": "Extract-Transform-Load基本流程示例",
        "nodes": [
            {
                "node_id": "extract_data",
                "operator_type": "data_input",
                "parameters": {
                    "file_type": "csv",
                    "file_path": "input/sales_data.csv",
                    "reading_options": {
                        "sep": ",",
                        "encoding": "utf-8"
                    }
                },
                "upstream_task_ids": []
            },
            {
                "node_id": "clean_data",
                "operator_type": "data_cleaning",
                "parameters": {
                    "cleaning_operations": [
                        {
                            "operation": "handle_missing",
                            "strategy": "fill",
                            "fill_value": 0
                        },
                        {
                            "operation": "remove_duplicates",
                            "keep": "first"
                        }
                    ]
                },
                "upstream_task_ids": ["extract_data"]
            },
            {
                "node_id": "load_data",
                "operator_type": "data_output",
                "parameters": {
                    "output_format": "csv",
                    "output_path": "output/cleaned_sales_data.csv",
                    "writing_options": {
                        "index": False
                    }
                },
                "upstream_task_ids": ["clean_data"]
            }
        ]
    }
    
    return example


@router.post("/schema/generate")
async def generate_output_schema(
    input_file_path: str,
    file_type: str = "csv"
):
    """根据输入文件生成输出数据模式"""
    try:
        import pandas as pd
        from pathlib import Path
        
        if not Path(input_file_path).exists():
            return {"error": f"File not found: {input_file_path}"}
        
        # 读取文件头几行来推断模式
        if file_type.lower() == "csv":
            df = pd.read_csv(input_file_path, nrows=100)
        elif file_type.lower() in ["xlsx", "xls"]:
            df = pd.read_excel(input_file_path, nrows=100)
        else:
            return {"error": f"Unsupported file type: {file_type}"}
        
        # 生成模式
        schema = {
            "columns": list(df.columns),
            "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
            "sample_data": df.head(3).to_dict("records"),
            "statistics": {
                "total_rows": len(df),
                "total_columns": len(df.columns),
                "null_counts": df.isnull().sum().to_dict()
            }
        }
        
        return {"schema": schema}
        
    except Exception as e:
        return {"error": f"Failed to generate schema: {str(e)}"}


@router.get("/suggestions/dag-optimization")
async def suggest_dag_optimization(dag_config: DAGConfig):
    """提供DAG优化建议"""
    suggestions = []
    
    # 检查是否有优化的机会
    nodes = dag_config.nodes
    
    # 检查数据输入节点
    data_input_nodes = [node for node in nodes if node.operator_type == "data_input"]
    if len(data_input_nodes) > 1:
        suggestions.append("Consider using a single data input node with multiple file configurations")
    
    # 检查清洗和转换的顺序
    cleaning_nodes = [node for node in nodes if node.operator_type == "data_cleaning"]
    transformation_nodes = [node for node in nodes if node.operator_type == "data_transformation"]
    
    if cleaning_nodes and transformation_nodes:
        suggestions.append("Consider combining data cleaning and transformation into fewer nodes")
    
    # 检查输出节点
    output_nodes = [node for node in nodes if node.operator_type == "data_output"]
    if len(output_nodes) > 3:
        suggestions.append("Consider consolidating output operations")
    
    # 检查孤立节点
    all_upstream = set()
    all_downstream = set()
    
    for node in nodes:
        all_upstream.update(node.upstream_task_ids)
        all_downstream.update([n.node_id for n in nodes if node.node_id in n.upstream_task_ids])
    
    isolated_nodes = set(node.node_id for node in nodes) - all_upstream - all_downstream
    if isolated_nodes:
        suggestions.append(f"Found isolated nodes: {isolated_nodes}. These nodes will not be executed.")
    
    # 性能建议
    if len(nodes) > 20:
        suggestions.append("Large DAG detected. Consider breaking into smaller DAGs for better maintainability.")
    
    return {
        "dag_id": dag_config.dag_id,
        "total_nodes": len(nodes),
        "optimization_suggestions": suggestions,
        "analysis": {
            "data_input_nodes": len(data_input_nodes),
            "data_output_nodes": len(output_nodes),
            "potential_parallel_execution": len(cleaning_nodes) + len(transformation_nodes)
        }
    }