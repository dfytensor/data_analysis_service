#!/usr/bin/env python3
"""
测试examples中的JSON配置
"""

import json
import asyncio
import pandas as pd
import os
from pathlib import Path

# 导入应用组件
from app.operators.data_input import DataInputOperator
from app.operators.data_cleaning import DataCleaningOperator
from app.operators.data_transformation import DataTransformationOperator
from app.operators.data_analysis import DataAnalysisOperator
from app.operators.data_merging import DataMergingOperator
from app.operators.data_output import DataOutputOperator
from app.engine.dag.dag_parser import DAGParser

def load_json_file(filepath):
    """加载JSON文件"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def test_data_input_operators():
    """测试数据输入操作器"""
    print("🔍 测试数据输入操作器...")
    
    # 测试CSV读取
    operator = DataInputOperator()
    parameters = {
        "file_type": "csv",
        "file_path": "data/sample_employees.csv",
        "reading_options": {
            "sep": ",",
            "encoding": "utf-8"
        }
    }
    
    try:
        result = asyncio.run(operator.execute(parameters))
        print(f"  ✅ CSV读取成功: {result.shape}")
        print(f"     列: {list(result.columns)}")
        return result
    except Exception as e:
        print(f"  ❌ CSV读取失败: {e}")
        return None

def test_data_cleaning_operators(data):
    """测试数据清洗操作器"""
    print("🔍 测试数据清洗操作器...")
    
    if data is None:
        print("  ⚠️ 跳过数据清洗测试（数据加载失败）")
        return None
    
    operator = DataCleaningOperator()
    
    # 测试缺失值处理
    parameters = {
        "cleaning_operations": [
            {
                "operation": "handle_missing",
                "strategy": "fill",
                "fill_value": "Unknown",
                "columns": ["name"]
            }
        ]
    }
    
    try:
        result = asyncio.run(operator.execute(parameters, data=data))
        print(f"  ✅ 缺失值处理成功: {result.shape}")
        return result
    except Exception as e:
        print(f"  ❌ 缺失值处理失败: {e}")
        return None

def test_data_analysis_operators(data):
    """测试数据分析操作器"""
    print("🔍 测试数据分析操作器...")
    
    if data is None:
        print("  ⚠️ 跳过数据分析测试（数据清洗失败）")
        return None
    
    operator = DataAnalysisOperator()
    
    # 测试分组聚合
    parameters = {
        "analysis_operations": [
            {
                "operation": "groupby_aggregate",
                "group_columns": ["department"],
                "aggregations": {
                    "salary": ["mean", "count"],
                    "age": ["mean"]
                }
            }
        ]
    }
    
    try:
        result = asyncio.run(operator.execute(parameters, data=data))
        print(f"  ✅ 分组聚合成功: {result.shape}")
        print(f"     列: {list(result.columns)}")
        return result
    except Exception as e:
        print(f"  ❌ 分组聚合失败: {e}")
        return None

def test_data_transformation_operators(data):
    """测试数据转换操作器"""
    print("🔍 测试数据转换操作器...")
    
    if data is None:
        print("  ⚠️ 跳过数据转换测试（数据清洗失败）")
        return None
    
    operator = DataTransformationOperator()
    
    # 测试列选择
    parameters = {
        "transformation_operations": [
            {
                "operation": "select_columns",
                "columns": ["name", "age", "department", "salary"]
            }
        ]
    }
    
    try:
        result = asyncio.run(operator.execute(parameters, data=data))
        print(f"  ✅ 列选择成功: {result.shape}")
        print(f"     列: {list(result.columns)}")
        return result
    except Exception as e:
        print(f"  ❌ 列选择失败: {e}")
        return None

def test_json_examples():
    """测试JSON示例文件"""
    print("\n📋 测试JSON配置示例...")
    
    examples = [
        ("examples/employee_analysis.json", "员工分析示例"),
        ("examples/data_cleaning.json", "数据清洗示例")
    ]
    
    for filepath, name in examples:
        print(f"\n  🔍 测试 {name}: {filepath}")
        try:
            if os.path.exists(filepath):
                config = load_json_file(filepath)
                print(f"    ✅ JSON文件加载成功")
                print(f"    📝 节点数量: {len(config.get('nodes', []))}")
                
                # 验证节点结构
                for i, node in enumerate(config.get('nodes', [])):
                    print(f"      节点{i+1}: {node.get('id', '未知')} ({node.get('operator', '未知')})")
            else:
                print(f"    ❌ 文件不存在: {filepath}")
        except Exception as e:
            print(f"    ❌ JSON加载失败: {e}")

def test_operator_mapping():
    """测试操作器映射"""
    print("\n🔧 测试操作器映射...")
    
    # 读取一个示例配置
    if os.path.exists("examples/employee_analysis.json"):
        config = load_json_file("examples/employee_analysis.json")
        
        operators_used = {}
        for node in config.get('nodes', []):
            op = node.get('operator', 'unknown')
            operators_used[op] = operators_used.get(op, 0) + 1
        
        print("  📊 使用的操作器统计:")
        for op, count in operators_used.items():
            print(f"    {op}: {count} 次")
            
        # 测试每个使用的操作器
        for op in operators_used.keys():
            print(f"  🔍 测试操作器: {op}")
            try:
                # 根据操作器类型选择对应的类
                op_class_map = {
                    "ReadCSV": DataInputOperator,
                    "ReadExcel": DataInputOperator,
                    "ReadJSON": DataInputOperator,
                    "ReadParquet": DataInputOperator,
                    "WriteCSV": DataOutputOperator,
                    "WriteExcel": DataOutputOperator,
                    "WriteJSON": DataOutputOperator,
                    "WriteParquet": DataOutputOperator,
                    "FillMissing": DataCleaningOperator,
                    "DropMissing": DataCleaningOperator,
                    "DropDuplicates": DataCleaningOperator,
                    "ConvertType": DataCleaningOperator,
                    "DetectOutliers": DataCleaningOperator,
                    "RenameColumns": DataTransformationOperator,
                    "SelectColumns": DataTransformationOperator,
                    "FilterRows": DataTransformationOperator,
                    "Sort": DataTransformationOperator,
                    "Sample": DataTransformationOperator,
                    "Pivot": DataTransformationOperator,
                    "GroupByAggregate": DataAnalysisOperator,
                    "Describe": DataAnalysisOperator,
                    "Correlation": DataAnalysisOperator,
                    "Ranking": DataAnalysisOperator,
                    "Join": DataMergingOperator,
                    "Concat": DataMergingOperator,
                    "Merge": DataMergingOperator
                }
                
                op_class = op_class_map.get(op)
                if op_class:
                    instance = op_class()
                    print(f"    ✅ {op} 操作器可以实例化")
                else:
                    print(f"    ❌ {op} 操作器未找到对应的类")
                    
            except Exception as e:
                print(f"    ❌ {op} 操作器实例化失败: {e}")

def main():
    """主测试函数"""
    print("🚀 开始验证数据分析服务示例...")
    
    # 确保在正确的目录
    if not os.path.exists("data/sample_employees.csv"):
        print("❌ 请在项目根目录运行此脚本")
        return
    
    # 测试各个组件
    data = test_data_input_operators()
    cleaned_data = test_data_cleaning_operators(data)
    analysis_data = test_data_analysis_operators(cleaned_data)
    transform_data = test_data_transformation_operators(cleaned_data)
    
    # 测试JSON示例
    test_json_examples()
    
    # 测试操作器映射
    test_operator_mapping()
    
    print("\n✅ 示例验证完成！")

if __name__ == "__main__":
    main()