# 测试配置文件

import pytest
import asyncio
from pathlib import Path
import tempfile
import json
import pandas as pd
import numpy as np

# 测试配置
TEST_CONFIG = {
    "test_data_dir": "tests/data",
    "test_output_dir": "tests/output", 
    "temp_dir": "tests/temp",
    "test_file_size_limit": 10 * 1024 * 1024,  # 10MB
    "test_timeout": 30,  # 30秒
    "concurrent_test_limit": 4
}

# 创建测试目录
Path(TEST_CONFIG["test_data_dir"]).mkdir(parents=True, exist_ok=True)
Path(TEST_CONFIG["test_output_dir"]).mkdir(parents=True, exist_ok=True)
Path(TEST_CONFIG["temp_dir"]).mkdir(parents=True, exist_ok=True)


def create_test_csv_data(filename: str, data_size: int = 1000):
    """创建测试CSV数据"""
    np.random.seed(42)  # 确保可重现性
    
    data = {
        'id': range(1, data_size + 1),
        'name': [f'Customer_{i}' for i in range(1, data_size + 1)],
        'age': np.random.randint(18, 80, data_size),
        'salary': np.random.normal(50000, 15000, data_size).round(2),
        'department': np.random.choice(['IT', 'Sales', 'Marketing', 'HR'], data_size),
        'join_date': pd.date_range('2020-01-01', periods=data_size, freq='D'),
        'performance_score': np.random.uniform(1, 10, data_size).round(2),
        'is_active': np.random.choice([True, False], data_size, p=[0.8, 0.2])
    }
    
    df = pd.DataFrame(data)
    df.to_csv(filename, index=False)
    return df


def create_test_excel_data(filename: str, data_size: int = 500):
    """创建测试Excel数据"""
    np.random.seed(42)
    
    data = {
        'product_id': range(1, data_size + 1),
        'product_name': [f'Product_{i}' for i in range(1, data_size + 1)],
        'category': np.random.choice(['Electronics', 'Clothing', 'Books', 'Toys'], data_size),
        'price': np.random.uniform(10, 1000, data_size).round(2),
        'stock_quantity': np.random.randint(0, 1000, data_size),
        'supplier_id': np.random.randint(1, 50, data_size)
    }
    
    df = pd.DataFrame(data)
    df.to_excel(filename, index=False)
    return df


def create_test_sales_data(filename: str, data_size: int = 2000):
    """创建测试销售数据"""
    np.random.seed(42)
    
    data = {
        'order_id': range(1, data_size + 1),
        'customer_id': np.random.randint(1, 1000, data_size),
        'product_id': np.random.randint(1, 100, data_size),
        'quantity': np.random.randint(1, 10, data_size),
        'unit_price': np.random.uniform(10, 500, data_size).round(2),
        'discount_rate': np.random.uniform(0, 0.3, data_size).round(2),
        'order_date': pd.date_range('2023-01-01', periods=data_size, freq='H'),
        'region': np.random.choice(['North', 'South', 'East', 'West'], data_size),
        'sales_rep': np.random.choice(['Rep_A', 'Rep_B', 'Rep_C', 'Rep_D'], data_size)
    }
    
    df = pd.DataFrame(data)
    df['total_amount'] = (df['quantity'] * df['unit_price'] * (1 - df['discount_rate'])).round(2)
    df.to_csv(filename, index=False)
    return df


def create_test_time_series_data(filename: str, data_size: int = 365):
    """创建测试时间序列数据"""
    np.random.seed(42)
    
    dates = pd.date_range('2023-01-01', periods=data_size, freq='D')
    
    # 生成有趋势的时间序列数据
    trend = np.linspace(100, 200, data_size)
    seasonal = 10 * np.sin(2 * np.pi * np.arange(data_size) / 365)
    noise = np.random.normal(0, 5, data_size)
    values = trend + seasonal + noise
    
    data = {
        'date': dates,
        'value': values.round(2),
        'category': np.random.choice(['A', 'B', 'C'], data_size),
        'external_factor': np.random.uniform(0.8, 1.2, data_size)
    }
    
    df = pd.DataFrame(data)
    df['adjusted_value'] = (df['value'] * df['external_factor']).round(2)
    df.to_csv(filename, index=False)
    return df


# 创建测试数据文件
def setup_test_data():
    """设置测试数据"""
    test_data_dir = Path(TEST_CONFIG["test_data_dir"])
    
    # CSV文件
    create_test_csv_data(test_data_dir / "employees.csv", 1000)
    create_test_sales_data(test_data_dir / "sales.csv", 2000)
    create_test_time_series_data(test_data_dir / "time_series.csv", 365)
    
    # Excel文件
    create_test_excel_data(test_data_dir / "products.xlsx", 500)
    
    print("测试数据已创建完成")


# 示例DAG配置
EXAMPLE_CONFIGS = {
    "simple_etl": {
        "dag_id": "simple_etl_example",
        "description": "简单ETL流程示例",
        "nodes": [
            {
                "node_id": "extract",
                "operator_type": "data_input",
                "parameters": {
                    "file_type": "csv",
                    "file_path": "tests/data/employees.csv",
                    "reading_options": {
                        "sep": ",",
                        "encoding": "utf-8"
                    }
                },
                "upstream_task_ids": []
            },
            {
                "node_id": "transform",
                "operator_type": "data_cleaning",
                "parameters": {
                    "cleaning_operations": [
                        {
                            "operation": "handle_missing",
                            "strategy": "mean",
                            "columns": ["salary", "performance_score"]
                        },
                        {
                            "operation": "remove_duplicates",
                            "subset": ["id"],
                            "keep": "first"
                        }
                    ]
                },
                "upstream_task_ids": ["extract"]
            },
            {
                "node_id": "load",
                "operator_type": "data_output",
                "parameters": {
                    "output_format": "csv",
                    "output_path": "tests/output/cleaned_employees.csv",
                    "writing_options": {
                        "index": False
                    }
                },
                "upstream_task_ids": ["transform"]
            }
        ]
    },
    
    "sales_analysis": {
        "dag_id": "sales_analysis_example",
        "description": "销售数据分析示例",
        "nodes": [
            {
                "node_id": "load_sales_data",
                "operator_type": "data_input",
                "parameters": {
                    "file_type": "csv",
                    "file_path": "tests/data/sales.csv"
                },
                "upstream_task_ids": []
            },
            {
                "node_id": "analyze_sales_by_region",
                "operator_type": "data_analysis",
                "parameters": {
                    "analysis_operations": [
                        {
                            "operation": "groupby_analysis",
                            "groupby_columns": ["region"],
                            "aggregation_dict": {
                                "total_amount": "sum",
                                "quantity": "sum",
                                "customer_id": "nunique"
                            }
                        }
                    ]
                },
                "upstream_task_ids": ["load_sales_data"]
            },
            {
                "node_id": "analyze_sales_by_product",
                "operator_type": "data_analysis",
                "parameters": {
                    "analysis_operations": [
                        {
                            "operation": "groupby_analysis",
                            "groupby_columns": ["product_id"],
                            "aggregation_dict": {
                                "total_amount": "sum",
                                "quantity": "sum"
                            }
                        }
                    ]
                },
                "upstream_task_ids": ["load_sales_data"]
            },
            {
                "node_id": "save_results",
                "operator_type": "data_output",
                "parameters": {
                    "output_format": "excel",
                    "output_path": "tests/output/sales_analysis_results.xlsx"
                },
                "upstream_task_ids": ["analyze_sales_by_region", "analyze_sales_by_product"]
            }
        ]
    },
    
    "multi_source_integration": {
        "dag_id": "multi_source_integration_example",
        "description": "多数据源整合示例",
        "nodes": [
            {
                "node_id": "load_employees",
                "operator_type": "data_input",
                "parameters": {
                    "file_type": "csv",
                    "file_path": "tests/data/employees.csv"
                },
                "upstream_task_ids": []
            },
            {
                "node_id": "load_products",
                "operator_type": "data_input",
                "parameters": {
                    "file_type": "excel",
                    "file_path": "tests/data/products.xlsx"
                },
                "upstream_task_ids": []
            },
            {
                "node_id": "merge_data",
                "operator_type": "data_merging",
                "parameters": {
                    "operation": "concat",
                    "axis": 0
                },
                "upstream_task_ids": ["load_employees", "load_products"]
            },
            {
                "node_id": "save_integrated_data",
                "operator_type": "data_output",
                "parameters": {
                    "output_format": "parquet",
                    "output_path": "tests/output/integrated_data.parquet"
                },
                "upstream_task_ids": ["merge_data"]
            }
        ]
    }
}


# 测试工具函数
def create_temp_file(content: str, suffix: str = ".csv") -> str:
    """创建临时文件"""
    with tempfile.NamedTemporaryFile(mode='w', suffix=suffix, delete=False, dir=TEST_CONFIG["temp_dir"]) as f:
        f.write(content)
        return f.name


def cleanup_test_files():
    """清理测试文件"""
    import shutil
    
    temp_dir = Path(TEST_CONFIG["temp_dir"])
    output_dir = Path(TEST_CONFIG["test_output_dir"])
    
    if temp_dir.exists():
        shutil.rmtree(temp_dir)
        temp_dir.mkdir(parents=True, exist_ok=True)
    
    if output_dir.exists():
        shutil.rmtree(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)


async def run_test_dag(dag_config: dict) -> dict:
    """运行测试DAG"""
    from app.engine.dag.dag_parser import DAGParser
    from app.engine.scheduler.task_scheduler import TaskScheduler
    from app.core.error_handling import error_handler
    
    try:
        # 解析DAG配置
        parser = DAGParser()
        parsed_config = parser.parse_config(dag_config)
        
        # 验证DAG结构
        if not parser.validate_dag_structure(parsed_config):
            return {"status": "failed", "error": "Invalid DAG structure"}
        
        # 创建任务调度器
        scheduler = TaskScheduler()
        
        # 提交任务
        task_id = await scheduler.submit_dag(parsed_config.dict())
        
        return {
            "status": "submitted", 
            "task_id": task_id,
            "dag_id": parsed_config.dag_id
        }
        
    except Exception as e:
        return {"status": "failed", "error": str(e)}


def compare_dataframes(df1: pd.DataFrame, df2: pd.DataFrame, tolerance: float = 1e-6) -> bool:
    """比较两个DataFrame是否相等"""
    try:
        # 检查形状
        if df1.shape != df2.shape:
            return False
        
        # 检查列名
        if list(df1.columns) != list(df2.columns):
            return False
        
        # 检查数据类型
        for col in df1.columns:
            if df1[col].dtype != df2[col].dtype:
                return False
        
        # 检查数值内容（对于数值列）
        numeric_cols = df1.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if not np.allclose(df1[col], df2[col], atol=tolerance):
                return False
        
        # 检查非数值内容
        for col in df1.columns:
            if col not in numeric_cols:
                if not df1[col].equals(df2[col]):
                    return False
        
        return True
        
    except Exception:
        return False


# 运行测试数据设置
if __name__ == "__main__":
    print("设置测试数据...")
    setup_test_data()
    print("测试数据设置完成")