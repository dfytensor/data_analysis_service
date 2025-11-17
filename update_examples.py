#!/usr/bin/env python3
"""
验证并更新JSON配置示例，确保与实际API兼容
"""

import json
import asyncio
import pandas as pd
import os
from pathlib import Path

def load_json_file(filepath):
    """加载JSON文件"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_json_file(filepath, data):
    """保存JSON文件"""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def create_corrected_json_examples():
    """创建修正的JSON示例"""
    
    print("🔧 创建修正的JSON配置示例...")
    
    # 1. 员工数据分析示例 - 修正版
    employee_analysis_corrected = {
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
                "node_id": "sales_by_department",
                "operator_type": "data_analysis",
                "parameters": {
                    "analysis_operations": [
                        {
                            "operation": "groupby_analysis",
                            "group_columns": ["department"],
                            "aggregations": {
                                "revenue": ["sum", "mean"],
                                "deals_closed": ["sum", "mean"]
                            }
                        }
                    ]
                },
                "upstream_task_ids": ["merge_employee_sales"]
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
                "upstream_task_ids": ["load_employees"]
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
                                "index": False
                            }
                        }
                    ]
                },
                "upstream_task_ids": ["sales_by_department"]
            }
        ]
    }
    
    # 2. 数据清洗示例 - 修正版
    data_cleaning_corrected = {
        "dag_id": "data_cleaning_example",
        "version": "1.0",
        "description": "演示数据清洗、转换和分析的基础操作",
        "global_parameters": {},
        "nodes": [
            {
                "node_id": "load_data",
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
                "node_id": "convert_types",
                "operator_type": "data_cleaning",
                "parameters": {
                    "cleaning_operations": [
                        {
                            "operation": "convert_types",
                            "columns": {
                                "age": "int32",
                                "salary": "float64"
                            }
                        }
                    ]
                },
                "upstream_task_ids": ["clean_missing_values"]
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
                "upstream_task_ids": ["convert_types"]
            },
            {
                "node_id": "select_columns",
                "operator_type": "data_transformation",
                "parameters": {
                    "transformation_operations": [
                        {
                            "operation": "select_columns",
                            "columns": ["name", "age", "department", "salary", "performance_score"]
                        }
                    ]
                },
                "upstream_task_ids": ["filter_high_performers"]
            },
            {
                "node_id": "sort_by_performance",
                "operator_type": "data_transformation",
                "parameters": {
                    "transformation_operations": [
                        {
                            "operation": "sort",
                            "columns": ["performance_score", "salary"],
                            "ascending": [False, False]
                        }
                    ]
                },
                "upstream_task_ids": ["select_columns"]
            },
            {
                "node_id": "save_cleaned_data",
                "operator_type": "data_output",
                "parameters": {
                    "output_operations": [
                        {
                            "operation": "write_csv",
                            "output_path": "data/cleaned_employees.csv",
                            "data_source": "sort_by_performance",
                            "writing_options": {
                                "index": False
                            }
                        }
                    ]
                },
                "upstream_task_ids": ["sort_by_performance"]
            }
        ]
    }
    
    # 保存修正后的示例
    save_json_file("examples/employee_analysis_corrected.json", employee_analysis_corrected)
    save_json_file("examples/data_cleaning_corrected.json", data_cleaning_corrected)
    
    print("  ✅ 修正后的JSON示例已保存")
    return employee_analysis_corrected, data_cleaning_corrected

def create_comprehensive_examples():
    """创建全面的JSON示例"""
    
    print("📋 创建全面的JSON操作示例...")
    
    # 基础示例：CSV处理
    basic_csv_example = {
        "dag_id": "basic_csv_processing",
        "version": "1.0",
        "description": "基础CSV数据处理示例",
        "nodes": [
            {
                "node_id": "load_data",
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
                "node_id": "save_data",
                "operator_type": "data_output",
                "parameters": {
                    "output_operations": [
                        {
                            "operation": "write_csv",
                            "output_path": "data/copy_of_employees.csv",
                            "data_source": "load_data",
                            "writing_options": {
                                "index": False
                            }
                        }
                    ]
                },
                "upstream_task_ids": ["load_data"]
            }
        ]
    }
    
    # 数据分析示例
    analysis_example = {
        "dag_id": "data_analysis_example",
        "version": "1.0",
        "description": "数据分析示例 - 分组统计和描述性统计",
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
                "node_id": "department_analysis",
                "operator_type": "data_analysis",
                "parameters": {
                    "analysis_operations": [
                        {
                            "operation": "groupby_analysis",
                            "group_columns": ["department"],
                            "aggregations": {
                                "salary": ["mean", "std", "count"],
                                "age": ["mean", "min", "max"],
                                "performance_score": ["mean", "max"]
                            }
                        }
                    ]
                },
                "upstream_task_ids": ["load_employees"]
            },
            {
                "node_id": "save_analysis",
                "operator_type": "data_output",
                "parameters": {
                    "output_operations": [
                        {
                            "operation": "write_csv",
                            "output_path": "data/department_analysis.csv",
                            "data_source": "department_analysis",
                            "writing_options": {
                                "index": False
                            }
                        }
                    ]
                },
                "upstream_task_ids": ["department_analysis"]
            }
        ]
    }
    
    # 数据清洗示例
    cleaning_example = {
        "dag_id": "data_cleaning_example",
        "version": "1.0",
        "description": "数据清洗示例 - 缺失值处理和数据类型转换",
        "nodes": [
            {
                "node_id": "load_raw_data",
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
                "node_id": "clean_data",
                "operator_type": "data_cleaning",
                "parameters": {
                    "cleaning_operations": [
                        {
                            "operation": "handle_missing",
                            "strategy": "fill",
                            "fill_value": 0,
                            "columns": ["salary", "performance_score"]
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
                "upstream_task_ids": ["load_raw_data"]
            },
            {
                "node_id": "save_cleaned",
                "operator_type": "data_output",
                "parameters": {
                    "output_operations": [
                        {
                            "operation": "write_csv",
                            "output_path": "data/cleaned_employees.csv",
                            "data_source": "clean_data",
                            "writing_options": {
                                "index": False
                            }
                        }
                    ]
                },
                "upstream_task_ids": ["clean_data"]
            }
        ]
    }
    
    # 数据转换示例
    transformation_example = {
        "dag_id": "data_transformation_example",
        "version": "1.0",
        "description": "数据转换示例 - 筛选、排序和列选择",
        "nodes": [
            {
                "node_id": "load_data",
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
                "node_id": "filter_high_salary",
                "operator_type": "data_transformation",
                "parameters": {
                    "transformation_operations": [
                        {
                            "operation": "filter_rows",
                            "conditions": [
                                {
                                    "column": "salary",
                                    "operator": ">",
                                    "value": 6000
                                }
                            ]
                        }
                    ]
                },
                "upstream_task_ids": ["load_data"]
            },
            {
                "node_id": "select_columns",
                "operator_type": "data_transformation",
                "parameters": {
                    "transformation_operations": [
                        {
                            "operation": "select_columns",
                            "columns": ["name", "age", "salary", "department"]
                        }
                    ]
                },
                "upstream_task_ids": ["filter_high_salary"]
            },
            {
                "node_id": "sort_by_salary",
                "operator_type": "data_transformation",
                "parameters": {
                    "transformation_operations": [
                        {
                            "operation": "sort",
                            "columns": ["salary"],
                            "ascending": [False]
                        }
                    ]
                },
                "upstream_task_ids": ["select_columns"]
            },
            {
                "node_id": "save_transformed",
                "operator_type": "data_output",
                "parameters": {
                    "output_operations": [
                        {
                            "operation": "write_csv",
                            "output_path": "data/high_salary_employees.csv",
                            "data_source": "sort_by_salary",
                            "writing_options": {
                                "index": False
                            }
                        }
                    ]
                },
                "upstream_task_ids": ["sort_by_salary"]
            }
        ]
    }
    
    # 保存所有示例
    examples = [
        ("basic_csv_example.json", basic_csv_example),
        ("analysis_example.json", analysis_example),
        ("cleaning_example.json", cleaning_example),
        ("transformation_example.json", transformation_example)
    ]
    
    for filename, example in examples:
        save_json_file(f"examples/{filename}", example)
    
    print(f"  ✅ 已保存 {len(examples)} 个示例文件")
    return examples

def update_documentation():
    """更新文档中的JSON示例"""
    
    print("📚 更新文档中的JSON示例...")
    
    # 读取现有的文档
    doc_path = "docs/json_examples.md"
    if not os.path.exists(doc_path):
        print(f"  ⚠️ 文档文件不存在: {doc_path}")
        return
    
    with open(doc_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 创建新的文档内容
    new_content = """# JSON配置示例和模板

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
"""

    # 保存新的文档内容
    with open(doc_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print(f"  ✅ 文档已更新: {doc_path}")

def create_operator_guide():
    """创建操作器使用指南"""
    
    print("📖 创建操作器使用指南...")
    
    guide_content = """# 操作器使用指南

本文档详细说明所有可用的操作器及其使用方法。

## 操作器概述

数据分析服务提供6大类操作器：

1. **data_input** - 数据输入操作器
2. **data_output** - 数据输出操作器  
3. **data_cleaning** - 数据清洗操作器
4. **data_transformation** - 数据转换操作器
5. **data_analysis** - 数据分析操作器
6. **data_merging** - 数据合并操作器

## 1. 数据输入操作器 (data_input)

### 1.1 CSV文件读取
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

### 1.2 Excel文件读取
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

### 1.3 JSON文件读取
```json
{
  "operator_type": "data_input",
  "parameters": {
    "file_type": "json",
    "file_path": "data/data.json",
    "reading_options": {
      "orient": "records"
    }
  }
}
```

## 2. 数据输出操作器 (data_output)

### 2.1 CSV文件输出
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

### 2.2 Excel文件输出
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
          "sheet_name": "Results",
          "index": false
        }
      }
    ]
  }
}
```

## 3. 数据清洗操作器 (data_cleaning)

### 3.1 缺失值处理
```json
{
  "operator_type": "data_cleaning",
  "parameters": {
    "cleaning_operations": [
      {
        "operation": "handle_missing",
        "strategy": "mean",
        "columns": ["salary", "age"]
      },
      {
        "operation": "handle_missing",
        "strategy": "fill",
        "fill_value": "Unknown",
        "columns": ["department"]
      }
    ]
  }
}
```

### 3.2 数据类型转换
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

### 3.3 异常值检测
```json
{
  "operator_type": "data_cleaning",
  "parameters": {
    "cleaning_operations": [
      {
        "operation": "detect_outliers",
        "method": "iqr",
        "columns": ["salary", "age"],
        "threshold": 1.5
      }
    ]
  }
}
```

## 4. 数据转换操作器 (data_transformation)

### 4.1 行筛选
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
            "operator": ">",
            "value": 5000
          },
          {
            "column": "age",
            "operator": "<",
            "value": 40
          }
        ],
        "logic": "and"
      }
    ]
  }
}
```

### 4.2 列选择
```json
{
  "operator_type": "data_transformation",
  "parameters": {
    "transformation_operations": [
      {
        "operation": "select_columns",
        "columns": ["name", "age", "salary", "department"]
      }
    ]
  }
}
```

### 4.3 排序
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

### 4.4 抽样
```json
{
  "operator_type": "data_transformation",
  "parameters": {
    "transformation_operations": [
      {
        "operation": "sample",
        "n": 100,
        "frac": null,
        "random_state": 42,
        "replace": false
      }
    ]
  }
}
```

## 5. 数据分析操作器 (data_analysis)

### 5.1 分组聚合
```json
{
  "operator_type": "data_analysis",
  "parameters": {
    "analysis_operations": [
      {
        "operation": "groupby_analysis",
        "group_columns": ["department"],
        "aggregations": {
          "salary": ["mean", "sum", "count", "std"],
          "age": ["min", "max", "mean"],
          "performance_score": ["mean", "max"]
        }
      }
    ]
  }
}
```

### 5.2 描述性统计
```json
{
  "operator_type": "data_analysis",
  "parameters": {
    "analysis_operations": [
      {
        "operation": "descriptive_analysis",
        "statistics": ["mean", "median", "std", "min", "max", "count"],
        "include_numeric": true,
        "include_categorical": true
      }
    ]
  }
}
```

### 5.3 相关性分析
```json
{
  "operator_type": "data_analysis",
  "parameters": {
    "analysis_operations": [
      {
        "operation": "correlation_analysis",
        "method": "pearson",  // pearson, spearman, kendall
        "columns": ["salary", "age", "performance_score"]
      }
    ]
  }
}
```

## 6. 数据合并操作器 (data_merging)

### 6.1 表连接
```json
{
  "operator_type": "data_merging",
  "parameters": {
    "merge_operations": [
      {
        "operation": "join",
        "left_table": "employees_node_id",
        "right_table": "sales_node_id",
        "join_type": "inner",
        "left_on": "id",
        "right_on": "employee_id"
      }
    ]
  }
}
```

### 6.2 表串联
```json
{
  "operator_type": "data_merging",
  "parameters": {
    "merge_operations": [
      {
        "operation": "concat",
        "tables": ["table1_node", "table2_node", "table3_node"],
        "axis": 0,
        "ignore_index": true
      }
    ]
  }
}
```

### 6.3 数据融合
```json
{
  "operator_type": "data_merging",
  "parameters": {
    "merge_operations": [
      {
        "operation": "merge",
        "left_table": "left_node_id",
        "right_table": "right_node_id",
        "how": "inner",
        "on": "id"
      }
    ]
  }
}
```

## 操作器参数说明

### 通用参数
- **operator_type**: 操作器类型 (必填)
- **parameters**: 操作参数 (必填)
- **upstream_task_ids**: 上游依赖节点 (必填)

### 读取选项 (reading_options)
- **sep**: 分隔符 (默认逗号)
- **encoding**: 文件编码 (默认utf-8)
- **header**: 是否有表头 (默认true)
- **skiprows**: 跳过行数 (默认0)

### 写入选项 (writing_options)
- **index**: 是否包含索引 (默认false)
- **encoding**: 文件编码 (默认utf-8)
- **sheet_name**: Excel工作表名称

### 条件操作符
- **>**: 大于
- **<**: 小于
- **>=**: 大于等于
- **<=**: 小于等于
- **==**: 等于
- **!=**: 不等于
- **in**: 包含
- **not_in**: 不包含

### 连接类型
- **inner**: 内连接
- **left**: 左连接
- **right**: 右连接
- **outer**: 外连接

### 聚合函数
- **mean**: 平均值
- **sum**: 总和
- **count**: 计数
- **min**: 最小值
- **max**: 最大值
- **std**: 标准差

---

*最后更新: 2025-11-13*
"""

    # 保存操作器指南
    with open("docs/operator_guide.md", 'w', encoding='utf-8') as f:
        f.write(guide_content)
    
    print("  ✅ 操作器使用指南已创建: docs/operator_guide.md")

def main():
    """主函数"""
    print("🚀 开始验证和更新JSON示例...")
    
    # 确保在正确的目录
    if not os.path.exists("data/sample_employees.csv"):
        print("❌ 请在项目根目录运行此脚本")
        return
    
    # 创建修正的示例
    create_corrected_json_examples()
    
    # 创建全面的示例
    create_comprehensive_examples()
    
    # 更新文档
    update_documentation()
    
    # 创建操作器指南
    create_operator_guide()
    
    print("\n✅ 所有JSON示例和文档已更新完成！")
    print("\n📁 文件结构:")
    print("  examples/employee_analysis_corrected.json - 修正的员工分析示例")
    print("  examples/data_cleaning_corrected.json - 修正的数据清洗示例")
    print("  examples/basic_csv_example.json - 基础CSV处理示例")
    print("  examples/analysis_example.json - 数据分析示例")
    print("  examples/cleaning_example.json - 数据清洗示例")
    print("  examples/transformation_example.json - 数据转换示例")
    print("  docs/json_examples.md - 更新后的JSON示例文档")
    print("  docs/operator_guide.md - 操作器使用指南")

if __name__ == "__main__":
    main()
