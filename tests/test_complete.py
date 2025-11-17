"""测试用例集合

这个文件包含了数据分析服务的所有测试用例，用于验证系统功能的正确性。
"""

import pytest
import pandas as pd
import numpy as np
import asyncio
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
import tempfile
import os
import json

# 导入应用组件
from main import app
from app.operators.data_input import DataInputOperator
from app.operators.data_cleaning import DataCleaningOperator
from app.operators.data_transformation import DataTransformationOperator
from app.operators.data_analysis import DataAnalysisOperator
from app.operators.data_merging import DataMergingOperator
from app.operators.data_output import DataOutputOperator
from app.engine.dag.dag_parser import DAGParser
from app.engine.scheduler.task_scheduler import TaskScheduler
from app.engine.executor.node_executor import NodeExecutor

# 创建测试客户端
client = TestClient(app)


class TestDataInputOperator:
    """数据输入操作器测试"""
    
    @pytest.fixture
    def sample_csv_data(self):
        """创建示例CSV数据"""
        return """id,name,age,salary,department
1,张三,25,5000,IT
2,李四,30,6000,IT
3,王五,28,5500,Marketing
4,赵六,35,7000,Sales
5,钱七,32,6500,Marketing"""
    
    def test_csv_reader(self, sample_csv_data):
        """测试CSV文件读取"""
        # 创建临时文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write(sample_csv_data)
            temp_file = f.name
        
        try:
            operator = DataInputOperator()
            
            # 测试参数
            parameters = {
                "file_type": "csv",
                "file_path": temp_file,
                "reading_options": {
                    "sep": ",",
                    "encoding": "utf-8"
                }
            }
            
            # 执行读取
            result = asyncio.run(operator.execute(parameters))
            
            # 验证结果
            assert isinstance(result, pd.DataFrame)
            assert result.shape == (5, 5)
            assert list(result.columns) == ['id', 'name', 'age', 'salary', 'department']
            assert len(result) == 5
            
        finally:
            # 清理临时文件
            os.unlink(temp_file)
    
    def test_excel_reader(self):
        """测试Excel文件读取"""
        # 创建示例数据
        data = {
            'id': [1, 2, 3],
            'name': ['A', 'B', 'C'],
            'value': [10, 20, 30]
        }
        df = pd.DataFrame(data)
        
        # 保存为Excel文件
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            df.to_excel(f.name, index=False)
            temp_file = f.name
        
        try:
            operator = DataInputOperator()
            
            parameters = {
                "file_type": "excel",
                "file_path": temp_file,
                "reading_options": {
                    "sheet_name": 0
                }
            }
            
            result = asyncio.run(operator.execute(parameters))
            
            assert isinstance(result, pd.DataFrame)
            assert result.shape == (3, 3)
            assert list(result.columns) == ['id', 'name', 'value']
            
        finally:
            os.unlink(temp_file)
    
    def test_invalid_file_type(self):
        """测试无效文件类型"""
        operator = DataInputOperator()
        
        parameters = {
            "file_type": "invalid_type",
            "file_path": "nonexistent.txt"
        }
        
        with pytest.raises(ValueError):
            asyncio.run(operator.execute(parameters))


class TestDataCleaningOperator:
    """数据清洗操作器测试"""
    
    @pytest.fixture
    def sample_dataframe(self):
        """创建示例DataFrame"""
        data = {
            'id': [1, 2, 3, 4, 5],
            'name': ['A', 'B', None, 'D', 'E'],
            'age': [25, 30, None, 35, 28],
            'salary': [5000, 6000, 5500, None, 7000]
        }
        return pd.DataFrame(data)
    
    def test_missing_value_handler_fill(self, sample_dataframe):
        """测试缺失值填充"""
        operator = DataCleaningOperator()
        
        parameters = {
            "cleaning_operations": [
                {
                    "operation": "handle_missing",
                    "strategy": "fill",
                    "fill_value": "Unknown",
                    "columns": ["name"]
                },
                {
                    "operation": "handle_missing",
                    "strategy": "fill",
                    "fill_value": 0,
                    "columns": ["age", "salary"]
                }
            ]
        }
        
        result = asyncio.run(operator.execute(parameters, data=sample_dataframe))
        
        assert not result['name'].isnull().any()
        assert not result['age'].isnull().any()
        assert not result['salary'].isnull().any()
        assert result['name'].iloc[2] == "Unknown"
        assert result['age'].iloc[2] == 0
    
    def test_duplicate_remover(self):
        """测试重复数据去除"""
        data = {
            'id': [1, 2, 2, 3, 3, 3],
            'name': ['A', 'B', 'B', 'C', 'C', 'C'],
            'value': [10, 20, 20, 30, 30, 30]
        }
        df = pd.DataFrame(data)
        
        operator = DataCleaningOperator()
        
        parameters = {
            "cleaning_operations": [
                {
                    "operation": "remove_duplicates",
                    "subset": ["id", "name"],
                    "keep": "first"
                }
            ]
        }
        
        result = asyncio.run(operator.execute(parameters, data=df))
        
        assert len(result) == 3
        assert list(result['id']) == [1, 2, 3]
    
    def test_data_type_conversion(self):
        """测试数据类型转换"""
        data = {
            'id': ['1', '2', '3'],
            'value': ['10.5', '20.3', '30.1'],
            'flag': ['true', 'false', 'true']
        }
        df = pd.DataFrame(data)
        
        operator = DataCleaningOperator()
        
        parameters = {
            "cleaning_operations": [
                {
                    "operation": "data_type_conversion",
                    "conversions": {
                        "id": "int64",
                        "value": "float64"
                    }
                }
            ]
        }
        
        result = asyncio.run(operator.execute(parameters, data=df))
        
        assert result['id'].dtype == 'int64'
        assert result['value'].dtype == 'float64'


class TestDataTransformationOperator:
    """数据转换操作器测试"""
    
    @pytest.fixture
    def sample_dataframe(self):
        """创建示例DataFrame"""
        data = {
            'old_name': ['A', 'B', 'C'],
            'value1': [10, 20, 30],
            'value2': [100, 200, 300],
            'category': ['X', 'Y', 'Z']
        }
        return pd.DataFrame(data)
    
    def test_column_renamer(self, sample_dataframe):
        """测试列重命名"""
        operator = DataTransformationOperator()
        
        parameters = {
            "transformation_operations": [
                {
                    "operation": "rename_columns",
                    "columns_mapping": {
                        "old_name": "new_name",
                        "value1": "v1",
                        "value2": "v2"
                    }
                }
            ]
        }
        
        result = asyncio.run(operator.execute(parameters, data=sample_dataframe))
        
        assert 'new_name' in result.columns
        assert 'v1' in result.columns
        assert 'v2' in result.columns
        assert 'old_name' not in result.columns
        assert 'value1' not in result.columns
    
    def test_column_selector(self, sample_dataframe):
        """测试列选择"""
        operator = DataTransformationOperator()
        
        parameters = {
            "transformation_operations": [
                {
                    "operation": "select_columns",
                    "columns": ["new_name", "v1"]
                }
            ]
        }
        
        result = asyncio.run(operator.execute(parameters, data=sample_dataframe))
        
        assert list(result.columns) == ['new_name', 'v1']
    
    def test_row_filter(self):
        """测试行过滤"""
        data = {
            'id': [1, 2, 3, 4, 5],
            'value': [10, 20, 30, 40, 50]
        }
        df = pd.DataFrame(data)
        
        operator = DataTransformationOperator()
        
        parameters = {
            "transformation_operations": [
                {
                    "operation": "filter_rows",
                    "condition": "value > 20"
                }
            ]
        }
        
        result = asyncio.run(operator.execute(parameters, data=df))
        
        assert len(result) == 3
        assert all(result['value'] > 20)
    
    def test_math_operation(self):
        """测试数学运算"""
        data = {
            'price': [10, 20, 30],
            'quantity': [2, 3, 4]
        }
        df = pd.DataFrame(data)
        
        operator = DataTransformationOperator()
        
        parameters = {
            "transformation_operations": [
                {
                    "operation": "math_operation",
                    "operations": [
                        {
                            "type": "multiply",
                            "source_columns": ["price", "quantity"],
                            "target_column": "total"
                        }
                    ]
                }
            ]
        }
        
        result = asyncio.run(operator.execute(parameters, data=df))
        
        assert 'total' in result.columns
        assert list(result['total']) == [20, 60, 120]


class TestDataAnalysisOperator:
    """数据分析操作器测试"""
    
    @pytest.fixture
    def sample_sales_data(self):
        """创建示例销售数据"""
        data = {
            'product': ['A', 'A', 'B', 'B', 'C', 'C'],
            'region': ['North', 'South', 'North', 'South', 'North', 'South'],
            'sales_amount': [100, 150, 200, 180, 300, 250],
            'quantity': [10, 15, 20, 18, 30, 25]
        }
        return pd.DataFrame(data)
    
    def test_groupby_aggregator(self, sample_sales_data):
        """测试分组聚合"""
        operator = DataAnalysisOperator()
        
        parameters = {
            "analysis_operations": [
                {
                    "operation": "groupby_analysis",
                    "groupby_columns": ["product"],
                    "aggregation_dict": {
                        "sales_amount": "sum",
                        "quantity": "sum"
                    }
                }
            ]
        }
        
        result = asyncio.run(operator.execute(parameters, data=sample_sales_data))
        
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 3  # 3个产品
        assert 'product' in result.columns
        assert 'sales_amount' in result.columns
        assert 'quantity' in result.columns
    
    def test_descriptive_stats(self, sample_sales_data):
        """测试描述性统计"""
        operator = DataAnalysisOperator()
        
        parameters = {
            "analysis_operations": [
                {
                    "operation": "descriptive_analysis",
                    "statistics": ["count", "mean", "std", "min", "max"]
                }
            ]
        }
        
        result = asyncio.run(operator.execute(parameters, data=sample_sales_data))
        
        assert isinstance(result, pd.DataFrame)
        assert 'statistic' in result.columns
        assert 'sales_amount' in result.columns
        assert 'quantity' in result.columns
    
    def test_correlation_analysis(self):
        """测试相关性分析"""
        data = {
            'x': [1, 2, 3, 4, 5],
            'y': [2, 4, 6, 8, 10],
            'z': [1, 1, 2, 2, 3]
        }
        df = pd.DataFrame(data)
        
        operator = DataAnalysisOperator()
        
        parameters = {
            "analysis_operations": [
                {
                    "operation": "correlation_analysis",
                    "method": "pearson"
                }
            ]
        }
        
        result = asyncio.run(operator.execute(parameters, data=df))
        
        assert isinstance(result, pd.DataFrame)
        assert 'variable1' in result.columns
        assert 'variable2' in result.columns
        assert 'correlation' in result.columns


class TestDataMergingOperator:
    """数据合并操作器测试"""
    
    def test_table_concatenator(self):
        """测试表连接"""
        data1 = {
            'id': [1, 2, 3],
            'name': ['A', 'B', 'C']
        }
        data2 = {
            'id': [4, 5, 6],
            'name': ['D', 'E', 'F']
        }
        df1 = pd.DataFrame(data1)
        df2 = pd.DataFrame(data2)
        
        operator = DataMergingOperator()
        
        all_data = {
            'df1': df1,
            'df2': df2
        }
        
        parameters = {
            "operation": "concat",
            "axis": 0
        }
        
        result = asyncio.run(operator.execute(parameters, all_data=all_data))
        
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 6
        assert list(result['id']) == [1, 2, 3, 4, 5, 6]


class TestDAGParser:
    """DAG解析器测试"""
    
    def test_valid_dag_structure(self):
        """测试有效的DAG结构"""
        dag_config = {
            "dag_id": "test_dag",
            "nodes": [
                {
                    "node_id": "node1",
                    "operator_type": "data_input",
                    "parameters": {}
                },
                {
                    "node_id": "node2",
                    "operator_type": "data_cleaning",
                    "parameters": {},
                    "upstream_task_ids": ["node1"]
                }
            ]
        }
        
        parser = DAGParser()
        parsed_config = parser.parse_config(dag_config)
        
        assert parsed_config.dag_id == "test_dag"
        assert len(parsed_config.nodes) == 2
        
        # 测试拓扑排序
        execution_order = parser.topological_sort(parsed_config)
        assert execution_order == ["node1", "node2"]
    
    def test_invalid_dag_structure(self):
        """测试无效的DAG结构"""
        dag_config = {
            "dag_id": "invalid_dag",
            "nodes": [
                {
                    "node_id": "node1",
                    "operator_type": "data_input",
                    "parameters": {}
                },
                {
                    "node_id": "node2",
                    "operator_type": "data_cleaning",
                    "parameters": {},
                    "upstream_task_ids": ["nonexistent"]  # 引用不存在的节点
                }
            ]
        }
        
        parser = DAGParser()
        parsed_config = parser.parse_config(dag_config)
        
        # 应该返回False，因为有无效的依赖
        assert not parser.validate_dag_structure(parsed_config)
    
    def test_dag_with_cycles(self):
        """测试有环的DAG"""
        dag_config = {
            "dag_id": "cyclic_dag",
            "nodes": [
                {
                    "node_id": "node1",
                    "operator_type": "data_input",
                    "parameters": {},
                    "upstream_task_ids": ["node3"]
                },
                {
                    "node_id": "node2",
                    "operator_type": "data_cleaning",
                    "parameters": {},
                    "upstream_task_ids": ["node1"]
                },
                {
                    "node_id": "node3",
                    "operator_type": "data_output",
                    "parameters": {},
                    "upstream_task_ids": ["node2"]
                }
            ]
        }
        
        parser = DAGParser()
        parsed_config = parser.parse_config(dag_config)
        
        # 应该返回False，因为存在环
        assert not parser.validate_dag_structure(parsed_config)


class TestAPIs:
    """API测试"""
    
    def test_health_check(self):
        """测试健康检查接口"""
        response = client.get("/health")
        assert response.status_code == 200
        assert "healthy" in response.json()["status"]
    
    def test_api_info(self):
        """测试API信息接口"""
        response = client.get("/api/v1/")
        assert response.status_code == 200
        data = response.json()
        assert "service" in data
        assert "version" in data
    
    def test_file_upload(self):
        """测试文件上传接口"""
        # 创建测试文件
        test_data = """id,name,value
1,A,10
2,B,20
3,C,30"""
        
        files = {
            "file": ("test.csv", test_data, "text/csv")
        }
        
        response = client.post("/api/v1/files/upload", files=files)
        
        assert response.status_code == 200
        data = response.json()
        assert "file_id" in data
        assert "filename" in data
    
    def test_file_list(self):
        """测试文件列表接口"""
        response = client.get("/api/v1/files/list")
        assert response.status_code == 200
        data = response.json()
        assert "files" in data
        assert "total_files" in data
    
    def test_task_submission(self):
        """测试任务提交接口"""
        dag_config = {
            "dag_id": "test_task",
            "nodes": [
                {
                    "node_id": "load_data",
                    "operator_type": "data_input",
                    "parameters": {
                        "file_type": "csv",
                        "file_path": "nonexistent.csv"  # 故意使用不存在的文件
                    }
                }
            ]
        }
        
        response = client.post(
            "/api/v1/tasks/submit",
            json={"dag_config": dag_config}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "task_id" in data
        assert "status" in data
    
    def test_system_info(self):
        """测试系统信息接口"""
        response = client.get("/api/v1/system/info")
        assert response.status_code == 200
        data = response.json()
        assert "service" in data
        assert "features" in data
    
    def test_monitoring_stats(self):
        """测试监控统计接口"""
        response = client.get("/api/v1/monitoring/stats")
        assert response.status_code == 200
        data = response.json()
        assert "active_tasks" in data
        assert "completed_tasks" in data


class TestPerformance:
    """性能测试"""
    
    def test_memory_usage_monitoring(self):
        """测试内存使用监控"""
        from app.core.performance import MemoryMonitor
        
        monitor = MemoryMonitor()
        stats = monitor.get_memory_stats()
        
        assert stats.total_memory_mb > 0
        assert stats.used_memory_mb >= 0
        assert stats.memory_usage_percent >= 0
        assert stats.memory_usage_percent <= 100
    
    def test_dataframe_optimization(self):
        """测试DataFrame内存优化"""
        from app.core.performance import MemoryOptimizedDataFrame
        
        # 创建一个大DataFrame
        data = {
            'id': range(10000),
            'name': [f'name_{i}' for i in range(10000)],
            'value': np.random.rand(10000)
        }
        df = pd.DataFrame(data)
        
        optimized_df = MemoryOptimizedDataFrame(df)
        optimizations = optimized_df.optimize_dtypes()
        
        assert optimizations > 0
        assert optimized_df.optimized == True
    
    def test_chunk_processing(self):
        """测试分块处理"""
        from app.core.performance import ChunkProcessor
        
        # 创建测试数据
        data = {
            'id': range(1000),
            'value': np.random.rand(1000)
        }
        df = pd.DataFrame(data)
        
        processor = ChunkProcessor(chunk_size=100)
        result = processor.process_dataframe_chunks(
            df, 
            lambda chunk, idx: chunk  # 简单返回chunk
        )
        
        assert len(result) > 0


class TestErrorHandling:
    """错误处理测试"""
    
    def test_file_not_found_error(self):
        """测试文件未找到错误"""
        from app.core.error_handling import error_handler
        
        error_info = error_handler.register_error(
            error_id="test_error",
            level=error_handler.ErrorLevel.ERROR,
            category=error_handler.ErrorCategory.FILE_IO,
            message="File not found",
            details={"file_path": "nonexistent.csv"}
        )
        
        assert error_info.error_id == "test_error"
        assert error_info.category == error_handler.ErrorCategory.FILE_IO
    
    def test_retry_mechanism(self):
        """测试重试机制"""
        from app.core.error_handling import RetryStrategy
        
        strategy = RetryStrategy(max_retries=3, backoff_factor=2.0)
        
        # 测试重试次数计算
        delay1 = strategy.calculate_delay(1)
        delay2 = strategy.calculate_delay(2)
        delay3 = strategy.calculate_delay(3)
        
        assert delay1 > 0
        assert delay2 > delay1
        assert delay3 > delay2
    
    def test_circuit_breaker(self):
        """测试熔断器"""
        from app.core.error_handling import CircuitBreaker
        
        circuit_breaker = CircuitBreaker(failure_threshold=2, recovery_timeout=5)
        
        def failing_function():
            raise Exception("Test error")
        
        # 第一次失败
        try:
            circuit_breaker.call(failing_function)
        except:
            pass
        
        assert circuit_breaker.failure_count == 1
        assert circuit_breaker.state == "CLOSED"
        
        # 第二次失败
        try:
            circuit_breaker.call(failing_function)
        except:
            pass
        
        assert circuit_breaker.failure_count == 2
        assert circuit_breaker.state == "OPEN"


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v"])