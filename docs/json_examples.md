# JSON配置示例和模板

本文件包含了完整的JSON配置示例和模板，您可以直接使用或基于这些示例进行修改。

## 目录

1. [基础配置模板](#1-基础配置模板)
2. [完整示例配置](#2-完整示例配置)
3. [操作器参数详解](#3-操作器参数详解)
4. [常见错误排查](#4-常见错误排查)

---

## 1. 基础配置模板

### 1.1 简单的CSV处理流程

```json
{
  "dag_id": "simple_csv_processing",
  "version": "1.0",
  "description": "最简单CSV数据读取和保存流程",
  "nodes": [
    {
      "node_id": "load_data",
      "operator_type": "data_input",
      "parameters": {
        "file_type": "csv",
        "file_path": "data/your_data.csv",
        "reading_options": {
          "sep": ",",
          "encoding": "utf-8"
        }
      },
      "upstream_task_ids": []
    },
    {
      "node_id": "save_data",
      "operator_type": "data_output",
      "parameters": {
        "output_operations": [
          {
            "operation": "write_csv",
            "output_path": "data/output.csv",
            "data_source": "load_data",
            "writing_options": {
              "index": false
            }
          }
        ]
      },
      "upstream_task_ids": ["load_data"]
    }
  ]
}
```

### 1.2 数据清洗模板

```json
{
  "dag_id": "data_cleaning_template",
  "version": "1.0",
  "description": "数据清洗流程模板",
  "nodes": [
    {
      "node_id": "load_data",
      "operator_type": "data_input",
      "parameters": {
        "file_type": "csv",
        "file_path": "data/raw_data.csv"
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
            "fill_value": 0,
            "columns": ["numeric_columns"]
          },
          {
            "operation": "convert_types",
            "columns": {
              "age": "int32",
              "salary": "float64"
            }
          }
        ]
      },
      "upstream_task_ids": ["load_data"]
    }
  ]
}
```

---

## 2. 完整示例配置

### 2.1 员工数据分析示例

**功能**: 综合分析员工信息和销售数据
**文件**: examples/employee_analysis_corrected.json

```json
{
  "dag_id": "employee_analysis_example",
  "version": "1.0",
  "description": "分析员工基本信息和销售数据，包括部门统计、绩效分析等",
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
            "group_columns": ["department"],
            "aggregations": {
              "salary": ["mean", "max", "min", "count"],
              "age": ["mean"],
              "performance_score": ["mean"]
            }
          }
        ]
      },
      "upstream_task_ids": ["load_employees"]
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
      "upstream_task_ids": ["load_employees", "load_sales"]
    },
    {
      "node_id": "save_results",
      "operator_type": "data_output",
      "parameters": {
        "output_operations": [
          {
            "operation": "write_csv",
            "output_path": "data/analysis_results.csv",
            "data_source": "employee_stats",
            "writing_options": {
              "index": false
            }
          }
        ]
      },
      "upstream_task_ids": ["employee_stats"]
    }
  ]
}
```

### 2.2 数据清洗示例

**功能**: 演示数据清洗和基础转换操作
**文件**: examples/data_cleaning_corrected.json

```json
{
  "dag_id": "data_cleaning_example",
  "version": "1.0",
  "description": "演示数据清洗、转换和分析的基础操作",
  "nodes": [
    {
      "node_id": "load_data",
      "operator_type": "data_input",
      "parameters": {
        "file_type": "csv",
        "file_path": "data/sample_employees.csv"
      },
      "upstream_task_ids": []
    },
    {
      "node_id": "clean_missing_values",
      "operator_type": "data_cleaning",
      "parameters": {
        "cleaning_operations": [
          {
            "operation": "handle_missing",
            "strategy": "mean",
            "columns": ["salary", "performance_score"]
          }
        ]
      },
      "upstream_task_ids": ["load_data"]
    },
    {
      "node_id": "filter_high_performers",
      "operator_type": "data_transformation",
      "parameters": {
        "transformation_operations": [
          {
            "operation": "filter_rows",
            "conditions": [
              {
                "column": "performance_score",
                "operator": ">=",
                "value": 80
              }
            ]
          }
        ]
      },
      "upstream_task_ids": ["clean_missing_values"]
    }
  ]
}
```

---

## 3. 操作器参数详解

### 3.1 data_input 操作器

**用途**: 读取各种格式的数据文件

#### CSV文件读取
```json
{
  "operator_type": "data_input",
  "parameters": {
    "file_type": "csv",
    "file_path": "data/employees.csv",
    "reading_options": {
      "sep": ",",
      "encoding": "utf-8",
      "header": true,
      "skiprows": 0
    }
  }
}
```

#### Excel文件读取
```json
{
  "operator_type": "data_input",
  "parameters": {
    "file_type": "excel",
    "file_path": "data/data.xlsx",
    "reading_options": {
      "sheet_name": 0,
      "header": true
    }
  }
}
```

### 3.2 data_output 操作器

**用途**: 将数据保存为各种格式

#### CSV文件输出
```json
{
  "operator_type": "data_output",
  "parameters": {
    "output_operations": [
      {
        "operation": "write_csv",
        "output_path": "data/output.csv",
        "data_source": "previous_node_id",
        "writing_options": {
          "index": false,
          "encoding": "utf-8"
        }
      }
    ]
  }
}
```

#### Excel文件输出
```json
{
  "operator_type": "data_output",
  "parameters": {
    "output_operations": [
      {
        "operation": "write_excel",
        "output_path": "data/output.xlsx",
        "data_source": "previous_node_id",
        "writing_options": {
          "sheet_name": "Results"
        }
      }
    ]
  }
}
```

### 3.3 data_cleaning 操作器

**用途**: 数据清洗和预处理

#### 缺失值处理
```json
{
  "operator_type": "data_cleaning",
  "parameters": {
    "cleaning_operations": [
      {
        "operation": "handle_missing",
        "strategy": "mean",  // mean, median, mode, fill
        "fill_value": 0,     // 当strategy为fill时使用
        "columns": ["salary", "age"]  // 指定列，null表示所有列
      }
    ]
  }
}
```

#### 数据类型转换
```json
{
  "operator_type": "data_cleaning",
  "parameters": {
    "cleaning_operations": [
      {
        "operation": "convert_types",
        "columns": {
          "age": "int32",
          "salary": "float64",
          "hire_date": "datetime64"
        }
      }
    ]
  }
}
```

### 3.4 data_transformation 操作器

**用途**: 数据转换和变形

#### 行筛选
```json
{
  "operator_type": "data_transformation",
  "parameters": {
    "transformation_operations": [
      {
        "operation": "filter_rows",
        "conditions": [
          {
            "column": "salary",
            "operator": ">",  // >, <, >=, <=, ==, !=, in, not_in
            "value": 5000
          }
        ]
      }
    ]
  }
}
```

#### 列选择
```json
{
  "operator_type": "data_transformation",
  "parameters": {
    "transformation_operations": [
      {
        "operation": "select_columns",
        "columns": ["name", "age", "salary"]
      }
    ]
  }
}
```

#### 排序
```json
{
  "operator_type": "data_transformation",
  "parameters": {
    "transformation_operations": [
      {
        "operation": "sort",
        "columns": ["salary", "age"],
        "ascending": [false, true]
      }
    ]
  }
}
```

### 3.5 data_analysis 操作器

**用途**: 数据分析和统计

#### 分组聚合
```json
{
  "operator_type": "data_analysis",
  "parameters": {
    "analysis_operations": [
      {
        "operation": "groupby_analysis",
        "group_columns": ["department"],
        "aggregations": {
          "salary": ["mean", "sum", "count"],
          "age": ["min", "max"],
          "performance_score": ["mean", "std"]
        }
      }
    ]
  }
}
```

#### 描述性统计
```json
{
  "operator_type": "data_analysis",
  "parameters": {
    "analysis_operations": [
      {
        "operation": "descriptive_analysis",
        "statistics": ["mean", "median", "std", "min", "max"],
        "include_numeric": true,
        "include_categorical": true
      }
    ]
  }
}
```

### 3.6 data_merging 操作器

**用途**: 数据合并和连接

#### 表连接
```json
{
  "operator_type": "data_merging",
  "parameters": {
    "merge_operations": [
      {
        "operation": "join",
        "left_table": "table_a_node_id",
        "right_table": "table_b_node_id",
        "join_type": "inner",  // inner, left, right, outer
        "left_on": "id",
        "right_on": "foreign_id"
      }
    ]
  }
}
```

#### 表串联
```json
{
  "operator_type": "data_merging",
  "parameters": {
    "merge_operations": [
      {
        "operation": "concat",
        "tables": ["table1", "table2", "table3"],
        "axis": 0,  // 0: 垂直串联, 1: 水平串联
        "ignore_index": true
      }
    ]
  }
}
```

---

## 4. 常见错误排查

### 4.1 文件路径错误
```
错误: FileNotFoundError: [Errno 2] No such file or directory
解决: 确保文件路径相对于服务根目录，检查文件是否存在
```

### 4.2 操作器类型错误
```
错误: ValueError: Unknown operator_type
解决: 使用正确的operator_type: data_input, data_output, data_cleaning, data_transformation, data_analysis, data_merging
```

### 4.3 依赖关系错误
```
错误: Dependency cycle detected
解决: 检查节点间的upstream_task_ids，确保没有循环依赖
```

### 4.4 数据源错误
```
错误: Data source not found
解决: 检查data_source参数，确保引用的节点ID存在
```

### 4.5 列不存在错误
```
错误: KeyError: 'column_name'
解决: 检查DataFrame中的实际列名，确保操作参数中的列名正确
```

---

## 5. 使用建议

1. **从简单开始**: 先使用基础示例，确保基本功能正常
2. **逐步构建**: 复杂流程拆分为多个简单步骤
3. **验证数据**: 每个步骤后检查数据形状和内容
4. **错误处理**: 为关键操作添加适当的错误处理
5. **测试**: 使用小数据集测试JSON配置
6. **文档化**: 为复杂的JSON配置添加清晰的注释

---

*最后更新: 2025-11-13*
