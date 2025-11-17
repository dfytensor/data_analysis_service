# API接口详细文档

## 目录

1. [API概述](#1-api概述)
2. [认证和授权](#2-认证和授权)
3. [通用响应格式](#3-通用响应格式)
4. [文件管理API](#4-文件管理api)
5. [任务管理API](#5-任务管理api)
6. [结果管理API](#6-结果管理api)
7. [监控API](#7-监控api)
8. [系统API](#8-系统api)
9. [验证API](#9-验证api)
10. [WebSocket API](#10-websocket-api)
11. [错误代码](#11-错误代码)
12. [API限制和配额](#12-api限制和配额)

---

## 1. API概述

### 1.1 基本信息

- **Base URL**: `http://localhost:8000/api/v1`
- **协议**: HTTP/HTTPS
- **数据格式**: JSON
- **字符编码**: UTF-8

> 注意：验证脚本 [verify_all_apis.py](file:///E:/data_analysis_service/verify_all_apis.py) 使用端口 8001，请确保服务在该端口运行或相应修改脚本配置。

### 1.2 端点列表

| 功能模块 | 端点 | 方法 | 描述 |
|---------|------|------|------|
| 文件管理 | `/files/upload` | POST | 上传文件 |
| 文件管理 | `/files/list` | GET | 列出文件 |
| 文件管理 | `/files/{file_id}/info` | GET | 获取文件信息 |
| 文件管理 | `/files/{file_id}` | DELETE | 删除文件 |
| 任务管理 | `/tasks/submit` | POST | 提交任务 |
| 任务管理 | `/tasks/{task_id}/status` | GET | 获取任务状态 |
| 任务管理 | `/tasks/{task_id}/dag/status` | GET | 获取DAG状态 |
| 任务管理 | `/tasks/{task_id}` | DELETE | 取消任务 |
| 任务管理 | `/tasks/` | GET | 列出任务 |
| 任务管理 | `/tasks/ws/{task_id}` | WebSocket | 实时监控 |
| 结果管理 | `/results/task/{task_id}` | GET | 获取任务结果 |
| 结果管理 | `/results/download/{file_path}` | GET | 下载结果文件 |
| 结果管理 | `/results/export/{task_id}` | GET | 导出结果 |
| 监控 | `/monitoring/stats` | GET | 系统统计 |
| 监控 | `/monitoring/performance` | GET | 性能指标 |
| 监控 | `/monitoring/activity` | GET | 活动日志 |
| 系统 | `/system/info` | GET | 系统信息 |
| 系统 | `/system/config` | GET | 系统配置 |
| 系统 | `/system/status` | GET | 系统状态 |
| 验证 | `/validation/dag` | POST | 验证DAG配置 |
| 验证 | `/validation/operators` | GET | 操作器模板 |
| 验证 | `/validation/examples/basic-etl` | GET | ETL示例 |

---

## 2. 认证和授权

> **注意**: 当前版本不包含认证机制，所有API都是公开访问的。

### 2.1 未来版本的认证

计划在后续版本中支持以下认证方式：

- API Key认证
- JWT Token认证
- OAuth 2.0认证

---

## 3. 通用响应格式

### 3.1 成功响应

```json
{
  "success": true,
  "data": {
    // 响应数据
  },
  "message": "操作成功",
  "timestamp": "2024-11-09T13:33:34Z"
}
```

### 3.2 错误响应

```json
{
  "success": false,
  "error": {
    "code": "INVALID_FILE_TYPE",
    "message": "不支持的文件类型",
    "details": {
      "supported_types": [".csv", ".xlsx", ".parquet", ".json"],
      "received_type": ".txt"
    }
  },
  "timestamp": "2024-11-09T13:33:34Z"
}
```

### 3.3 分页响应

```json
{
  "success": true,
  "data": {
    "items": [...],
    "pagination": {
      "total": 100,
      "page": 1,
      "per_page": 20,
      "total_pages": 5
    }
  }
}
```

---

## 4. 文件管理API

### 4.1 上传文件

**POST** `/files/upload`

上传数据文件进行分析

**请求**:
- **Content-Type**: `multipart/form-data`
- **Body**:
  - `file` (file, required): 要上传的文件
  - `task_id` (string, optional): 关联的任务ID

**响应**:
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

**状态码**:
- `200`: 成功
- `400`: 文件类型不支持或文件过大
- `413`: 文件大小超过限制
- `500`: 服务器内部错误

### 4.2 列出文件

**GET** `/files/list`

获取已上传文件列表

**查询参数**:
- `file_type` (string, optional): 文件类型过滤（.csv, .xlsx, .parquet, .json）
- `limit` (integer, optional): 限制数量（默认100，最大1000）
- `offset` (integer, optional): 偏移量（默认0）

**响应**:
```json
{
  "files": [
    {
      "file_id": "uuid-1",
      "filename": "sales_data.csv",
      "file_path": "uploads/uuid-1.csv",
      "file_size": 1024,
      "upload_time": "2024-11-09T13:30:00Z",
      "file_type": ".csv"
    }
  ],
  "total_files": 1,
  "total_size": 1024
}
```

### 4.3 获取文件信息

**GET** `/files/{file_id}/info`

获取指定文件的详细信息

**路径参数**:
- `file_id` (string, required): 文件ID

**响应**:
```json
{
  "file_id": "uuid-1",
  "filename": "sales_data.csv",
  "file_path": "uploads/uuid-1.csv",
  "file_size": 1024,
  "file_type": ".csv",
  "created_at": "2024-11-09T13:30:00Z",
  "modified_at": "2024-11-09T13:30:00Z",
  "exists": true
}
```

### 4.4 删除文件

**DELETE** `/files/{file_id}`

删除指定文件

**路径参数**:
- `file_id` (string, required): 文件ID

**响应**:
```json
{
  "message": "File deleted successfully",
  "file_id": "uuid-1"
}
```

---

## 5. 任务管理API

### 5.1 提交任务

**POST** `/tasks/submit`

提交数据分析任务

**请求体**:
```json
{
  "dag_config": {
    "dag_id": "sales_analysis",
    "description": "销售数据分析",
    "nodes": [...]
  },
  "priority": 1,
  "timeout": 3600
}
```

**参数说明**:
- `dag_config` (object, required): DAG配置
- `priority` (integer, optional): 任务优先级（1-10，10为最高，默认1）
- `timeout` (integer, optional): 任务超时时间（秒，默认3600）

**响应**:
```json
{
  "task_id": "task-uuid-12345",
  "dag_id": "sales_analysis",
  "status": "pending",
  "message": "Task submitted successfully",
  "submitted_at": "2024-11-09T13:33:34Z"
}
```

### 5.2 获取任务状态

**GET** `/tasks/{task_id}/status`

获取任务执行状态

**路径参数**:
- `task_id` (string, required): 任务ID

**响应**:
```json
{
  "task_id": "task-uuid-12345",
  "dag_id": "sales_analysis",
  "status": "running",
  "progress_percentage": 65.5,
  "started_at": "2024-11-09T13:33:34Z",
  "completed_at": null,
  "error_message": null,
  "node_statuses": [
    {
      "node_id": "load_data",
      "status": "completed",
      "progress": 100.0,
      "start_time": "2024-11-09T13:33:34Z",
      "end_time": "2024-11-09T13:33:40Z",
      "execution_time": 6.0
    },
    {
      "node_id": "clean_data",
      "status": "running",
      "progress": 80.0,
      "start_time": "2024-11-09T13:33:40Z",
      "end_time": null,
      "execution_time": 15.0
    }
  ]
}
```

**状态值**:
- `pending`: 等待执行
- `running`: 正在执行
- `completed`: 已完成
- `failed`: 失败
- `cancelled`: 已取消
- `retrying`: 重试中

### 5.3 获取DAG状态

**GET** `/tasks/{task_id}/dag/status`

获取DAG执行状态

**响应**:
```json
{
  "dag_id": "sales_analysis",
  "total_nodes": 5,
  "completed_nodes": 3,
  "failed_nodes": 0,
  "running_nodes": 1,
  "progress_percentage": 60.0,
  "status": "running",
  "execution_order": [
    "load_data",
    "clean_data", 
    "transform_data",
    "analyze_data",
    "export_results"
  ]
}
```

### 5.4 取消任务

**DELETE** `/tasks/{task_id}`

取消正在执行的任务

**路径参数**:
- `task_id` (string, required): 任务ID

**响应**:
```json
{
  "message": "Task cancelled successfully",
  "task_id": "task-uuid-12345"
}
```

### 5.5 列出任务

**GET** `/tasks/`

获取任务列表

**查询参数**:
- `status` (string, optional): 状态过滤
- `limit` (integer, optional): 限制数量（默认100，最大1000）
- `offset` (integer, optional): 偏移量（默认0）

**响应**:
```json
{
  "tasks": [
    {
      "task_id": "task-uuid-1",
      "dag_id": "sales_analysis",
      "status": "completed",
      "progress": 100.0,
      "start_time": "2024-11-09T13:30:00Z"
    }
  ],
  "total": 1
}
```

---

## 6. 结果管理API

### 6.1 获取任务结果

**GET** `/results/task/{task_id}`

获取任务的执行结果

**路径参数**:
- `task_id` (string, required): 任务ID

**响应**:
```json
{
  "task_id": "task-uuid-12345",
  "dag_id": "sales_analysis",
  "status": "completed",
  "started_at": "2024-11-09T13:33:34Z",
  "completed_at": "2024-11-09T13:35:20Z",
  "total_execution_time": 106.0,
  "node_results": [
    {
      "node_id": "load_data",
      "status": "completed",
      "result_path": "output/load_data.parquet",
      "result_info": {
        "rows": 1000,
        "columns": 10
      },
      "execution_time": 5.2,
      "memory_usage": 5242880
    }
  ],
  "output_files": [
    "output/analysis_results.csv",
    "output/summary.json"
  ],
  "summary": {
    "total_processed_rows": 1000,
    "data_quality_score": 95.5,
    "processing_time": 106.0,
    "memory_peak": 10485760
  }
}
```

### 6.2 下载结果文件

**GET** `/results/download/{file_path:path}`

下载指定的结果文件

**路径参数**:
- `file_path` (string, required): 文件路径

**响应**: 文件下载

### 6.3 导出结果

**GET** `/results/export/{task_id}`

导出任务结果为JSON格式

**路径参数**:
- `task_id` (string, required): 任务ID

**查询参数**:
- `format` (string, optional): 导出格式（默认json，支持json, csv）

**响应**:
```json
{
  "task_id": "task-uuid-12345",
  "export_time": "2024-11-09T13:35:25Z",
  "format": "json",
  "data": {
    "summary": {
      "total_tasks": 5,
      "completed_tasks": 5,
      "failed_tasks": 0
    },
    "results": [
      {
        "node_id": "load_data",
        "status": "completed",
        "data": [...]
      }
    ]
  }
}
```

---

## 7. 监控API

### 7.1 系统统计

**GET** `/monitoring/stats`

获取系统运行统计

**响应**:
```json
{
  "active_tasks": 3,
  "completed_tasks": 150,
  "failed_tasks": 2,
  "total_files": 45,
  "total_memory_usage": 104857600,
  "uptime": 3600
}
```

### 7.2 性能指标

**GET** `/monitoring/performance`

获取系统性能指标

**响应**:
```json
{
  "timestamp": "2024-11-09T13:33:34Z",
  "cpu": {
    "usage_percent": 25.5,
    "cores": 4
  },
  "memory": {
    "total": 8589934592,
    "available": 4294967296,
    "used": 4294967296,
    "usage_percent": 50.0
  },
  "disk": {
    "total": 107374182400,
    "used": 53687091200,
    "free": 53687091200,
    "usage_percent": 50.0
  }
}
```

### 7.3 活动日志

**GET** `/monitoring/activity`

获取最近的活动日志

**响应**:
```json
{
  "activities": [
    {
      "timestamp": "2024-11-09T13:33:34Z",
      "type": "task_completed",
      "description": "Task dag_example_123 completed successfully",
      "task_id": "task_123"
    }
  ]
}
```

### 7.4 系统告警

**GET** `/monitoring/alerts`

获取系统告警

**响应**:
```json
{
  "alerts": [
    {
      "id": "alert_1",
      "level": "warning",
      "message": "High memory usage detected",
      "timestamp": "2024-11-09T13:33:34Z",
      "resolved": false
    }
  ]
}
```

---

## 8. 系统API

### 8.1 系统信息

**GET** `/system/info`

获取系统基本信息

**响应**:
```json
{
  "service": {
    "name": "数据分析服务",
    "version": "1.0.0",
    "description": "基于DAG的Pandas数据分析引擎",
    "uptime_start": "2024-11-09T13:30:00Z"
  },
  "python": {
    "version": "3.9.7",
    "executable": "/usr/bin/python3"
  },
  "platform": {
    "system": "Linux",
    "machine": "x86_64",
    "processor": "x86_64",
    "python_version": "3.9.7"
  },
  "features": {
    "dag_execution": true,
    "parallel_processing": true,
    "file_upload": true,
    "websocket_monitoring": true,
    "result_storage": true,
    "error_handling": true
  }
}
```

### 8.2 系统配置

**GET** `/system/config`

获取系统配置信息

**响应**:
```json
{
  "api": {
    "version": "v1",
    "debug": false,
    "host": "0.0.0.0",
    "port": 8000
  },
  "data_processing": {
    "max_file_size": 104857600,
    "allowed_file_types": [".csv", ".xlsx", ".xls", ".parquet", ".json"],
    "memory_limit": "2GB",
    "chunk_size": 10000,
    "max_concurrent_tasks": 4
  },
  "task_execution": {
    "task_timeout": 3600,
    "max_retries": 3
  },
  "storage": {
    "temp_dir": "temp",
    "output_dir": "output"
  }
}
```

### 8.3 系统状态

**GET** `/system/status`

获取系统运行状态

**响应**:
```json
{
  "status": "running",
  "timestamp": "2024-11-09T13:33:34Z",
  "uptime": "running",
  "health": "healthy",
  "load": "normal"
}
```

---

## 9. 验证API

### 9.1 验证DAG配置

**POST** `/validation/dag`

验证DAG配置的有效性

**请求体**: DAG配置对象

**响应**:
```json
{
  "valid": true,
  "errors": [],
  "warnings": ["Consider using caching for large datasets"],
  "suggestions": [
    "Enable parallel processing for better performance",
    "Add data validation steps"
  ]
}
```

### 9.2 获取操作器模板

**GET** `/validation/operators`

获取可用的操作器模板

**响应**:
```json
{
  "operators": [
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
          "file_path": "sales_data.csv"
        }
      }
    }
  ]
}
```

### 9.3 获取ETL示例

**GET** `/validation/examples/basic-etl`

获取基础ETL流程示例

**响应**:
```json
{
  "dag_id": "basic_etl_example",
  "description": "Extract-Transform-Load基本流程示例",
  "nodes": [...]
}
```

---

## 10. WebSocket API

### 10.1 任务实时监控

**WebSocket** `/tasks/ws/{task_id}`

实时监控任务执行进度

**连接参数**:
- `task_id` (string, required): 任务ID

**消息格式**:

#### 任务更新消息
```json
{
  "type": "task_update",
  "task_id": "task-uuid-12345",
  "status": "running",
  "progress": 65.5,
  "message": "Task is running normally",
  "timestamp": "2024-11-09T13:33:34Z"
}
```

#### 节点更新消息
```json
{
  "type": "node_update", 
  "task_id": "task-uuid-12345",
  "node_id": "clean_data",
  "status": "running",
  "progress": 80.0,
  "current_operation": "Processing missing values",
  "timestamp": "2024-11-09T13:33:34Z"
}
```

#### 错误消息
```json
{
  "type": "error",
  "task_id": "task-uuid-12345",
  "node_id": "load_data",
  "error": "File not found",
  "details": {
    "file_path": "input/data.csv"
  },
  "timestamp": "2024-11-09T13:33:34Z"
}
```

---

## 11. 错误代码

### 11.1 HTTP状态码

| 状态码 | 说明 | 常见原因 |
|--------|------|----------|
| 200 | 成功 | 操作成功完成 |
| 400 | 请求错误 | 参数错误、文件格式不支持 |
| 401 | 未认证 | 需要认证（未来版本） |
| 403 | 禁止访问 | 权限不足（未来版本） |
| 404 | 资源不存在 | 任务ID、文件ID不存在 |
| 413 | 文件过大 | 超过文件大小限制 |
| 429 | 请求过多 | 超出API限制 |
| 500 | 服务器错误 | 内部错误 |
| 503 | 服务不可用 | 系统维护或过载 |

### 11.2 业务错误代码

| 错误代码 | 说明 | 解决方案 |
|----------|------|----------|
| INVALID_DAG_CONFIG | DAG配置无效 | 检查DAG配置的格式和必填字段 |
| INVALID_FILE_TYPE | 文件类型不支持 | 使用支持的文件格式 |
| FILE_TOO_LARGE | 文件过大 | 减小文件大小或启用分块上传 |
| TASK_NOT_FOUND | 任务不存在 | 检查任务ID是否正确 |
| TASK_ALREADY_RUNNING | 任务已在运行 | 等待当前任务完成或取消任务 |
| INSUFFICIENT_MEMORY | 内存不足 | 启用分块处理或增加系统内存 |
| INVALID_NODE_CONFIG | 节点配置无效 | 检查节点参数和依赖关系 |
| FILE_PROCESSING_ERROR | 文件处理错误 | 检查文件格式和内容 |
| DEPENDENCY_ERROR | 依赖关系错误 | 检查DAG中的节点依赖 |
| RESOURCE_UNAVAILABLE | 资源不可用 | 检查系统资源状态 |

---

## 12. API限制和配额

### 12.1 请求限制

| 类型 | 限制 | 说明 |
|------|------|------|
| 并发任务数 | 4 | 同时执行的最大任务数 |
| 单文件大小 | 100MB | 单个文件的最大大小 |
| 请求频率 | 100/分钟 | 每分钟最大请求数 |
| 任务超时 | 1小时 | 任务最大执行时间 |
| 重试次数 | 3 | 失败任务的最大重试次数 |

### 12.2 响应时间

- **健康检查**: < 100ms
- **文件上传**: 根据文件大小变化
- **任务提交**: < 1s
- **状态查询**: < 500ms
- **结果下载**: 根据文件大小变化

### 12.3 数据保留

| 数据类型 | 保留时间 | 说明 |
|----------|----------|------|
| 任务记录 | 7天 | 任务执行记录 |
| 结果文件 | 30天 | 分析结果文件 |
| 日志文件 | 30天 | 系统日志 |
| 临时文件 | 24小时 | 临时处理文件 |

---

**文档版本**: 1.0.0  
**最后更新**: 2024-11-09  
**API版本**: v1.0