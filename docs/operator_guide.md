# 操作器使用指南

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
