# 数据分析服务使用教程

## 目录

1. [系统安装和配置指南](#1-系统安装和配置指南)
2. [快速开始](#2-快速开始)
3. [API接口详细文档](#3-api接口详细文档)
4. [JSON配置示例和模板](#4-json配置示例和模板)
5. [常见用例和最佳实践](#5-常见用例和最佳实践)
6. [故障排除和调试](#6-故障排除和调试)
7. [高级特性](#7-高级特性)

---

## 1. 系统安装和配置指南

### 1.1 环境要求

- Python 3.8+
- 内存：最少2GB，推荐4GB+
- 磁盘空间：至少1GB可用空间
- 操作系统：Linux/macOS/Windows

### 1.2 安装步骤

#### 步骤1：克隆或下载项目

```bash
# 如果使用Git
git clone <repository-url>
cd data_analysis_service

# 或者直接解压下载的项目包
unzip data_analysis_service.zip
cd data_analysis_service
```

#### 步骤2：创建虚拟环境

```bash
# 使用Python venv
python -m venv venv

# 激活虚拟环境
# Linux/macOS:
source venv/bin/activate

# Windows:
venv\\Scripts\\activate
```

#### 步骤3：安装依赖

```bash
pip install -r requirements.txt
```

#### 步骤4：配置环境变量（可选）

创建 `.env` 文件：

```env
# API配置
DEBUG=false
HOST=0.0.0.0
PORT=8000

# 数据处理配置
MAX_FILE_SIZE=104857600
ALLOWED_FILE_TYPES=.csv,.xlsx,.xls,.parquet,.json
TEMP_DIR=temp
OUTPUT_DIR=output

# 内存管理
MEMORY_LIMIT=2GB
CHUNK_SIZE=10000
MAX_CONCURRENT_TASKS=4

# 任务配置
TASK_TIMEOUT=3600
MAX_RETRIES=3
```

#### 步骤5：启动服务

```bash
# 开发模式
python main.py

# 或者使用uvicorn
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 1.3 验证安装

服务启动后，访问以下URL验证：

- API信息：http://localhost:8000/
- 健康检查：http://localhost:8000/health
- API文档：http://localhost:8000/docs

---

## 2. 快速开始

### 2.1 第一个数据分析任务

让我们从一个简单的CSV数据分析任务开始。

#### 步骤1：准备数据

创建示例CSV文件 `sales_data.csv`：

```csv
id,customer_name,product,quantity,price,date
1,张三,笔记本电脑,2,5999.00,2024-01-15
2,李四,手机,1,2999.00,2024-01-16
3,王五,平板电脑,3,1999.00,2024-01-17
4,赵六,笔记本电脑,1,5999.00,2024-01-18
5,钱七,手机,2,2999.00,2024-01-19
```

#### 步骤2：上传文件

使用API上传文件：

```bash
curl -X POST "http://localhost:8000/api/v1/files/upload" \\
     -H "accept: application/json" \\
     -H "Content-Type: multipart/form-data" \\
     -F "file=@sales_data.csv"
```

响应示例：

```json
{
  "file_id": "uuid-here",
  "filename": "sales_data.csv",
  "file_path": "uploads/uuid.csv",
  "file_size": 245,
  "upload_time": "2024-11-09T13:33:34Z",
  "file_type": ".csv"
}
```

#### 步骤3：提交数据分析任务

创建DAG配置 `analysis_config.json`：

```json
{
  "dag_id": "sales_analysis_basic",
  "description": "基本销售数据分析",
  "nodes": [
    {
      "node_id": "load_sales_data",
      "operator_type": "data_input",
      "parameters": {
        "file_type": "csv",
        "file_path": "uploads/uuid.csv",
        "reading_options": {
          "sep": ",",
          "encoding": "utf-8"
        }
      },
      "upstream_task_ids": []
    },
    {
      "node_id": "clean_sales_data",
      "operator_type": "data_cleaning",
      "parameters": {
        "cleaning_operations": [
          {
            "operation": "handle_missing",
            "strategy": "fill",
            "fill_value": 0
          }
        ]
      },
      "upstream_task_ids": ["load_sales_data"]
    },
    {
      "node_id": "analyze_sales",
      "operator_type": "data_analysis",
      "parameters": {
        "analysis_operations": [
          {
            "operation": "groupby_analysis",
            "groupby_columns": ["product"],
            "aggregation_dict": {
              "quantity": "sum",
              "price": "mean"
            }
          }
        ]
      },
      "upstream_task_ids": ["clean_sales_data"]
    },
    {
      "node_id": "save_results",
      "operator_type": "data_output",
      "parameters": {
        "output_format": "csv",
        "output_path": "output/sales_analysis_results.csv",
        "writing_options": {
          "index": false
        }
      },
      "upstream_task_ids": ["analyze_sales"]
    }
  ]
}
```

提交任务：

```bash
curl -X POST "http://localhost:8000/api/v1/tasks/submit" \\
     -H "accept: application/json" \\
     -H "Content-Type: application/json" \\
     -d @analysis_config.json
```

#### 步骤4：监控任务进度

```bash
# 获取任务状态
curl -X GET "http://localhost:8000/api/v1/tasks/{task_id}/status"

# 或者使用WebSocket实时监控
# WebSocket连接：ws://localhost:8000/api/v1/tasks/ws/{task_id}
```

#### 步骤5：获取结果

```bash
# 获取任务结果
curl -X GET "http://localhost:8000/api/v1/results/task/{task_id}"

# 下载结果文件
curl -X GET "http://localhost:8000/api/v1/results/download/output/sales_analysis_results.csv"
```

### 2.2 使用 verify_all_apis.py 验证示例

数据分析服务提供了一个验证脚本 [verify_all_apis.py](file:///E:/data_analysis_service/verify_all_apis.py)，可以用来验证所有示例配置是否能正确运行：

1. 确保服务正在运行：
   ```bash
   cd data_analysis_service
   python -m uvicorn main:app --host 0.0.0.0 --port 8001
   ```

2. 在另一个终端中运行验证脚本：
   ```bash
   python verify_all_apis.py
   ```

3. 脚本将自动执行以下操作：
   - 检查服务健康状态
   - 加载所有示例JSON配置文件
   - 提交每个配置到API
   - 等待任务完成
   - 获取并保存结果到 `test_results` 目录
   - 生成测试报告

---

## 3. API接口详细文档

### 3.1 基础信息

- **Base URL**: `http://localhost:8000/api/v1`
- **Content-Type**: `application/json`
- **认证**: 当前版本无认证要求

### 3.2 文件管理API

#### 3.2.1 上传文件

**POST** `/files/upload`

上传数据文件（支持CSV、Excel、Parquet、JSON）

**请求参数**:
- `file`: 文件（multipart/form-data）
- `task_id`: 任务ID（可选，form data）

**响应示例**:
```json
{
  "file_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "filename": "sales_data.csv",
  "file_path": "uploads/a1b2c3d4.csv",
  "file_size": 1234,
  "upload_time": "2024-11-09T13:33:34Z",
  "file_type": ".csv"
}
```

#### 3.2.2 列出文件

**GET** `/files/list`

获取已上传文件列表

**查询参数**:
- `file_type`: 文件类型过滤
- `limit`: 限制数量（默认100）
- `offset`: 偏移量（默认0）

**响应示例**:
```json
{
  "files": [...],
  "total_files": 10,
  "total_size": 123456
}
```

#### 3.2.3 获取文件信息

**GET** `/files/{file_id}/info`

获取指定文件的详细信息

#### 3.2.4 删除文件

**DELETE** `/files/{file_id}`

删除指定文件

### 3.3 任务管理API

#### 3.3.1 提交任务

**POST** `/tasks/submit`

提交数据分析任务

**请求体**:
```json
{
  "dag_config": {
    "dag_id": "task_id",
    "nodes": [...]
  },
  "priority": 1,
  "timeout": 3600
}
```

**响应示例**:
```json
{
  "task_id": "task-uuid",
  "dag_id": "task_id",
  "status": "pending",
  "message": "Task submitted successfully",
  "submitted_at": "2024-11-09T13:33:34Z"
}
```

#### 3.3.2 获取任务状态

**GET** `/tasks/{task_id}/status`

获取任务执行状态

**响应示例**:
```json
{
  "task_id": "task-uuid",
  "dag_id": "task_id",
  "status": "running",
  "progress_percentage": 45.5,
  "started_at": "2024-11-09T13:33:34Z",
  "node_statuses": [
    {
      "node_id": "load_data",
      "status": "completed",
      "progress": 100.0
    },
    {
      "node_id": "clean_data",
      "status": "running",
      "progress": 75.0
    }
  ]
}
```

#### 3.3.3 获取DAG状态

**GET** `/tasks/{task_id}/dag/status`

获取DAG执行状态

#### 3.3.4 取消任务

**DELETE** `/tasks/{task_id}`

取消正在执行的任务

#### 3.3.5 列出任务

**GET** `/tasks/`

获取任务列表

**查询参数**:
- `status`: 状态过滤
- `limit`: 限制数量
- `offset`: 偏移量

### 3.4 结果管理API

#### 3.4.1 获取任务结果

**GET** `/results/task/{task_id}`

获取任务的执行结果

#### 3.4.2 下载结果文件

**GET** `/results/download/{file_path:path}`

下载指定的结果文件

#### 3.4.3 导出结果

**GET** `/results/export/{task_id}`

导出任务结果为JSON格式

### 3.5 监控API

#### 3.5.1 系统统计

**GET** `/monitoring/stats`

获取系统运行统计

#### 3.5.2 性能指标

**GET** `/monitoring/performance`

获取系统性能指标

#### 3.5.3 最近活动

**GET** `/monitoring/activity`

获取最近的活动日志

### 3.6 系统API

#### 3.6.1 系统信息

**GET** `/system/info`

获取系统基本信息

#### 3.6.2 系统配置

**GET** `/system/config`

获取系统配置信息

#### 3.6.3 系统状态

**GET** `/system/status`

获取系统运行状态

### 3.7 验证API

#### 3.7.1 验证DAG配置

**POST** `/validation/dag`

验证DAG配置的有效性

#### 3.7.2 获取操作器模板

**GET** `/validation/operators`

获取可用的操作器模板

#### 3.7.3 获取ETL示例

**GET** `/validation/examples/basic-etl`

获取基础ETL流程示例

---

## 4. JSON配置示例和模板

### 4.1 基础数据清洗流程

``json
{
  "dag_id": "data_cleaning_basic",
  "description": "基础数据清洗流程",
  "nodes": [
    {
      "node_id": "load_data",
      "operator_type": "data_input",
      "parameters": {
        "file_type": "csv",
        "file_path": "input/data.csv",
        "reading_options": {
          "sep": ",",
          "encoding": "utf-8",
          "header": 0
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
            "strategy": "mean",
            "columns": ["price", "quantity"]
          },
          {
            "operation": "remove_duplicates",
            "subset": ["id"],
            "keep": "first"
          },
          {
            "operation": "data_type_conversion",
            "conversions": {
              "date": "datetime64[ns]",
              "price": "float64"
            }
          }
        ]
      },
      "upstream_task_ids": ["load_data"]
    },
    {
      "node_id": "save_cleaned_data",
      "operator_type": "data_output",
      "parameters": {
        "output_format": "csv",
        "output_path": "output/cleaned_data.csv",
        "writing_options": {
          "index": false
        }
      },
      "upstream_task_ids": ["clean_data"]
    }
  ]
}
```

以下示例可以直接用于 [verify_all_apis.py](file:///E:/data_analysis_service/verify_all_apis.py) 脚本进行测试：

### 4.2 完整员工分析流程 (employee_analysis_corrected.json)

``json
{
  "dag_id": "employee_analysis_example",
  "version": "1.0",
  "description": "分析员工基本信息和销售数据，包括部门统计、绩效分析等",
  "global_parameters": {},
  "nodes": [
    {
      "node_id": "load_employees",
      "operator_type": "data_input",
      "parameters": {
        "file_type": "csv",
        "file_path": "data/sample_employees.csv",
        "reading_options": {
          "sep": ",",
          "encoding": "utf-8"
        }
      },
      "upstream_task_ids": []
    },
    {
      "node_id": "load_sales",
      "operator_type": "data_input",
      "parameters": {
        "file_type": "csv",
        "file_path": "data/sample_sales.csv",
        "reading_options": {
          "sep": ",",
          "encoding": "utf-8"
        }
      },
      "upstream_task_ids": []
    },
    {
      "node_id": "employee_stats",
      "operator_type": "data_analysis",
      "parameters": {
        "analysis_operations": [
          {
            "operation": "groupby_analysis",
            "group_columns": [
              "department"
            ],
            "aggregations": {
              "salary": [
                "mean",
                "max",
                "min",
                "count"
              ],
              "age": [
                "mean"
              ],
              "performance_score": [
                "mean"
              ]
            }
          }
        ]
      },
      "upstream_task_ids": [
        "load_employees"
      ]
    },
    {
      "node_id": "merge_employee_sales",
      "operator_type": "data_merging",
      "parameters": {
        "merge_operations": [
          {
            "operation": "join",
            "left_table": "load_employees",
            "right_table": "load_sales",
            "join_type": "inner",
            "left_on": "id",
            "right_on": "employee_id"
          }
        ]
      },
      "upstream_task_ids": [
        "load_employees",
        "load_sales"
      ]
    },
    {
      "node_id": "sales_by_department",
      "operator_type": "data_analysis",
      "parameters": {
        "analysis_operations": [
          {
            "operation": "groupby_analysis",
            "group_columns": [
              "department"
            ],
            "aggregations": {
              "revenue": [
                "sum",
                "mean"
              ],
              "deals_closed": [
                "sum",
                "mean"
              ]
            }
          }
        ]
      },
      "upstream_task_ids": [
        "merge_employee_sales"
      ]
    },
    {
      "node_id": "top_performers",
      "operator_type": "data_transformation",
      "parameters": {
        "transformation_operations": [
          {
            "operation": "filter_rows",
            "conditions": [
              {
                "column": "performance_score",
                "operator": ">",
                "value": 85
              }
            ]
          }
        ]
      },
      "upstream_task_ids": [
        "load_employees"
      ]
    },
    {
      "node_id": "save_results",
      "operator_type": "data_output",
      "parameters": {
        "output_operations": [
          {
            "operation": "write_csv",
            "output_path": "data/analysis_results.csv",
            "data_source": "sales_by_department",
            "writing_options": {
              "index": false
            }
          }
        ]
      },
      "upstream_task_ids": [
        "sales_by_department"
      ]
    }
  ]
}
```

### 4.2 销售数据分析流程

``json
{
  "dag_id": "sales_analysis",
  "description": "销售数据分析",
  "nodes": [
    {
      "node_id": "load_sales_data",
      "operator_type": "data_input",
      "parameters": {
        "file_type": "csv",
        "file_path": "input/sales.csv"
      },
      "upstream_task_ids": []
    },
    {
      "node_id": "load_customer_data",
      "operator_type": "data_input",
      "parameters": {
        "file_type": "csv",
        "file_path": "input/customers.csv"
      },
      "upstream_task_ids": []
    },
    {
      "node_id": "merge_sales_customer",
      "operator_type": "data_merging",
      "parameters": {
        "operation": "join",
        "left_key": "customer_id",
        "right_key": "id",
        "how": "left"
      },
      "upstream_task_ids": ["load_sales_data", "load_customer_data"]
    },
    {
      "node_id": "analyze_sales_by_product",
      "operator_type": "data_analysis",
      "parameters": {
        "analysis_operations": [
          {
            "operation": "groupby_analysis",
            "groupby_columns": ["product_name"],
            "aggregation_dict": {
              "amount": "sum",
              "quantity": "sum"
            }
          }
        ]
      },
      "upstream_task_ids": ["merge_sales_customer"]
    },
    {
      "node_id": "calculate_trends",
      "operator_type": "data_analysis",
      "parameters": {
        "analysis_operations": [
          {
            "operation": "trend_analysis",
            "date_column": "sale_date",
            "value_column": "amount",
            "method": "linear_regression"
          }
        ]
      },
      "upstream_task_ids": ["merge_sales_customer"]
    },
    {
      "node_id": "save_analysis_results",
      "operator_type": "data_output",
      "parameters": {
        "output_format": "excel",
        "output_path": "output/sales_analysis.xlsx",
        "writing_options": {
          "sheet_name": "Analysis Results"
        }
      },
      "upstream_task_ids": ["analyze_sales_by_product", "calculate_trends"]
    }
  ]
}
```

### 4.3 复杂ETL流程

``json
{
  "dag_id": "complex_etl",
  "description": "复杂ETL流程",
  "global_parameters": {
    "encoding": "utf-8",
    "memory_limit": "2GB"
  },
  "nodes": [
    {
      "node_id": "extract_csv_data",
      "operator_type": "data_input",
      "parameters": {
        "file_type": "csv",
        "file_path": "input/source_data.csv",
        "reading_options": {
          "sep": ",",
          "chunksize": 10000
        }
      },
      "upstream_task_ids": []
    },
    {
      "node_id": "extract_excel_data",
      "operator_type": "data_input",
      "parameters": {
        "file_type": "excel",
        "file_path": "input/reference_data.xlsx",
        "reading_options": {
          "sheet_name": "Data"
        }
      },
      "upstream_task_ids": []
    },
    {
      "node_id": "data_transformation",
      "operator_type": "data_transformation",
      "parameters": {
        "transformation_operations": [
          {
            "operation": "rename_columns",
            "columns_mapping": {
              "old_name": "new_name",
              "id": "record_id"
            }
          },
          {
            "operation": "filter_rows",
            "condition": "price > 0"
          },
          {
            "operation": "date_processor",
            "date_columns": ["created_date"],
            "operations": ["parse", "extract_month", "extract_year"]
          }
        ]
      },
      "upstream_task_ids": ["extract_csv_data"]
    },
    {
      "node_id": "merge_data_sources",
      "operator_type": "data_merging",
      "parameters": {
        "operation": "join",
        "on": "record_id",
        "how": "outer"
      },
      "upstream_task_ids": ["data_transformation", "extract_excel_data"]
    },
    {
      "node_id": "data_validation",
      "operator_type": "data_cleaning",
      "parameters": {
        "cleaning_operations": [
          {
            "operation": "data_validation",
            "validation_rules": {
              "price": {
                "min_value": 0,
                "max_value": 999999
              },
              "email": {
                "regex_pattern": "^[\\\\w\\\\.-]+@[\\\\w\\\\.-]+\\\\.\\\\w+$"
              }
            }
          }
        ]
      },
      "upstream_task_ids": ["merge_data_sources"]
    },
    {
      "node_id": "generate_summary",
      "operator_type": "data_analysis",
      "parameters": {
        "analysis_operations": [
          {
            "operation": "descriptive_analysis",
            "statistics": ["count", "mean", "std", "min", "max"]
          }
        ]
      },
      "upstream_task_ids": ["data_validation"]
    },
    {
      "node_id": "export_to_multiple_formats",
      "operator_type": "data_output",
      "parameters": {
        "output_format": "parquet",
        "output_path": "output/final_data.parquet"
      },
      "upstream_task_ids": ["data_validation"]
    }
  ],
  "outputs": [
    {
      "node_id": "export_summary",
      "type": "data_output",
      "parameters": {
        "output_format": "json",
        "output_path": "output/summary.json"
      }
    }
  ]
}
```

### 4.4 时间序列分析流程

``json
{
  "dag_id": "time_series_analysis",
  "description": "时间序列数据分析",
  "nodes": [
    {
      "node_id": "load_time_series_data",
      "operator_type": "data_input",
      "parameters": {
        "file_type": "csv",
        "file_path": "input/time_series.csv"
      },
      "upstream_task_ids": []
    },
    {
      "node_id": "preprocess_time_data",
      "operator_type": "data_transformation",
      "parameters": {
        "transformation_operations": [
          {
            "operation": "date_processor",
            "date_columns": ["timestamp"],
            "operations": ["parse"],
            "output_format": "%Y-%m-%d"
          }
        ]
      },
      "upstream_task_ids": ["load_time_series_data"]
    },
    {
      "node_id": "time_series_analysis",
      "operator_type": "data_analysis",
      "parameters": {
        "analysis_operations": [
          {
            "operation": "time_series_analysis",
            "date_column": "timestamp",
            "value_column": "value",
            "frequency": "D"
          },
          {
            "operation": "trend_analysis",
            "date_column": "timestamp",
            "value_column": "value",
            "method": "linear_regression"
          }
        ]
      },
      "upstream_task_ids": ["preprocess_time_data"]
    },
    {
      "node_id": "save_ts_results",
      "operator_type": "data_output",
      "parameters": {
        "output_format": "csv",
        "output_path": "output/time_series_results.csv"
      },
      "upstream_task_ids": ["time_series_analysis"]
    }
  ]
}
```

---

## 5. 常见用例和最佳实践

### 5.1 基础数据清洗用例

**场景**: 清理销售数据中的缺失值、重复记录和格式错误

**最佳实践**:
1. 总是先验证输入数据的结构
2. 使用分步清洗，便于调试
3. 保存清洗前后的数据对比
4. 记录数据质量指标

**示例配置**:
```json
{
  "dag_id": "clean_sales_data",
  "nodes": [
    {
      "node_id": "validate_input",
      "operator_type": "data_cleaning",
      "parameters": {
        "cleaning_operations": [
          {
            "operation": "data_validation",
            "strict_mode": true
          }
        ]
      }
    },
    {
      "node_id": "handle_missing",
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
      "upstream_task_ids": ["validate_input"]
    }
  ]
}
```

### 5.2 复杂数据分析用例

**场景**: 分析多个数据源，进行关联分析

**最佳实践**:
1. 先验证各数据源的关联键
2. 使用外连接避免数据丢失
3. 分步骤验证中间结果
4. 合理设置内存限制

### 5.3 批量处理用例

**场景**: 处理大量文件

**最佳实践**:
1. 使用批量API提交任务
2. 设置合适的并发数
3. 监控内存使用
4. 使用检查点机制

### 5.4 性能优化最佳实践

1. **内存管理**:
   - 启用数据类型优化
   - 使用分块处理大文件
   - 及时清理临时数据
   - 设置内存警告阈值

2. **I/O优化**:
   - 使用Parquet格式存储中间结果
   - 启用缓存机制
   - 异步处理文件操作

3. **计算优化**:
   - 使用向量化操作
   - 合理设置并行度
   - 避免重复计算

### 5.5 错误处理最佳实践

1. **配置验证**:
   - 总是先验证DAG配置
   - 使用模板和示例
   - 检查文件路径

2. **运行时错误**:
   - 设置合理的重试次数
   - 使用检查点恢复
   - 记录详细错误信息

3. **资源管理**:
   - 设置任务超时
   - 监控资源使用
   - 及时清理资源

---

## 6. 故障排除和调试

### 6.1 常见问题

#### 6.1.1 文件上传失败

**问题**: 文件无法上传或上传后无法读取

**解决方案**:
1. 检查文件格式是否支持
2. 确认文件大小未超出限制
3. 验证文件路径权限

**调试命令**:
```bash
# 检查文件类型
file input/data.csv

# 检查文件权限
ls -la input/

# 测试文件读取
python -c "import pandas as pd; print(pd.read_csv('input/data.csv').shape)"
```

#### 6.1.2 任务执行失败

**问题**: 任务状态显示失败

**排查步骤**:
1. 检查DAG配置是否有效
2. 验证文件路径是否正确
3. 查看详细错误日志
4. 检查系统资源使用

**调试命令**:
```bash
# 验证DAG配置
curl -X POST "http://localhost:8000/api/v1/validation/dag" \\
     -H "Content-Type: application/json" \\
     -d @dag_config.json

# 查看任务详情
curl -X GET "http://localhost:8000/api/v1/tasks/{task_id}/status"

# 查看系统状态
curl -X GET "http://localhost:8000/system/status"
```

#### 6.1.3 内存不足

**问题**: 任务执行时内存使用过高

**解决方案**:
1. 启用数据类型优化
2. 使用分块处理
3. 调整并发任务数
4. 增加虚拟内存

**配置示例**:
```json
{
  "global_parameters": {
    "memory_limit": "4GB"
  }
}
```

#### 6.1.4 性能问题

**问题**: 任务执行速度慢

**优化建议**:
1. 启用缓存机制
2. 使用高效的数据格式（Parquet）
3. 优化DAG结构，减少不必要的数据传递
4. 合理设置并行度

### 6.2 调试工具

#### 6.2.1 日志分析

```bash
# 查看应用日志
tail -f logs/analysis_service.log

# 搜索错误日志
grep -i error logs/analysis_service.log

# 查看性能相关日志
grep -i "memory\\|performance" logs/analysis_service.log
```

#### 6.2.2 系统监控

```bash
# 查看系统资源使用
htop

# 查看内存使用
free -h

# 查看磁盘使用
df -h

# 查看网络连接
netstat -tulpn
```

#### 6.2.3 API测试

```bash
# 测试健康检查
curl http://localhost:8000/health

# 测试系统信息
curl http://localhost:8000/api/v1/system/info

# 测试系统性能
curl http://localhost:8000/api/v1/monitoring/performance
```

### 6.3 恢复机制

#### 6.3.1 检查点恢复

系统支持从检查点恢复任务执行：

```python
# 检查点会自动创建在 checkpoints/ 目录
# 从检查点恢复
# （这在代码中自动处理）
```

#### 6.3.2 任务重试

任务失败后会自动重试（最多3次）：

```json
{
  "global_parameters": {
    "max_retries": 3
  }
}
```

#### 6.3.3 错误通知

配置错误通知机制：

```python
# 错误会自动记录并可通过以下方式查看
curl http://localhost:8000/api/v1/monitoring/alerts
```

---

## 7. 高级特性

### 7.1 自定义操作器

您可以扩展系统功能，添加自定义操作器：

```python
from app.operators.base import BaseOperator

class CustomDataProcessor(BaseOperator):
    async def execute(self, parameters, data=None, all_data=None, context=None):
        # 实现自定义逻辑
        return processed_data
```

### 7.2 插件系统

支持通过插件扩展功能：

1. 创建插件目录结构
2. 实现插件接口
3. 注册插件

### 7.3 分布式处理

对于大规模数据处理，可以集成分布式计算框架：

1. 配置消息队列
2. 设置工作节点
3. 负载均衡配置

### 7.4 监控和告警

集成监控系统：

1. Prometheus指标收集
2. Grafana仪表板
3. 自定义告警规则

### 7.5 部署和扩展

#### 7.5.1 Docker部署

``dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### 7.5.2 生产环境配置

```yaml
# docker-compose.yml
version: '3.8'
services:
  analysis-service:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DEBUG=false
      - MAX_CONCURRENT_TASKS=8
    volumes:
      - ./data:/app/data
      - ./output:/app/output
    restart: unless-stopped
```

#### 7.5.3 负载均衡

```nginx
# nginx.conf
upstream analysis_service {
    server localhost:8000;
    server localhost:8001;
    server localhost:8002;
}

server {
    listen 80;
    location / {
        proxy_pass http://analysis_service;
    }
}
```

---

**文档版本**: 1.0.0  
**最后更新**: 2024-11-09  
**维护者**: MiniMax Agent