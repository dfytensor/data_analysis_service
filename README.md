# 数据分析服务

[![Python](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/fastapi-latest-009688.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

基于DAG（有向无环图）的Python数据分析服务，支持灵活定义复杂的数据处理流程并通过RESTful API执行。

## 🌟 特性

- **可视化数据处理流程**：通过JSON配置定义数据处理流程
- **多种数据源支持**：支持CSV、Excel、Parquet、JSON等多种格式
- **丰富的数据处理能力**：数据清洗、转换、分析、合并等操作
- **RESTful API**：易于集成的HTTP API接口
- **异步处理**：非阻塞式任务执行与状态监控
- **实时监控**：WebSocket支持实时任务进度监控
- **错误处理**：完善的异常处理与错误反馈机制

## 📁 项目结构

```
data_analysis_service/
├── app/                  # 主应用目录
│   ├── api/             # API接口层
│   ├── core/            # 核心配置与工具
│   ├── engine/          # 执行引擎
│   ├── operators/       # 数据操作器
│   └── schemas/         # 数据模型定义
├── examples/            # 示例配置文件
├── data/                # 示例数据文件
├── tests/               # 测试代码
├── main.py              # 应用入口
└── requirements.txt     # 依赖包列表
```

## 🚀 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 启动服务

```bash
uvicorn main:app --reload
```

服务默认运行在 `http://localhost:8000`

### 访问API文档

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 🔧 核心组件

### 操作器 (Operators)

| 操作器 | 功能 |
|-------|------|
| data_input | 数据读取 (CSV, Excel, Parquet, JSON) |
| data_output | 数据输出 |
| data_cleaning | 数据清洗 |
| data_transformation | 数据转换 |
| data_analysis | 数据分析 |
| data_merging | 数据合并 |

### API 端点

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/` | 服务根路径 |
| GET | `/health` | 健康检查 |
| POST | `/api/v1/tasks/submit` | 提交任务 |
| GET | `/api/v1/tasks/{task_id}/status` | 获取任务状态 |
| GET | `/api/v1/tasks/{task_id}/dag/status` | 获取DAG状态 |
| DELETE | `/api/v1/tasks/{task_id}` | 取消任务 |
| GET | `/api/v1/results/task/{task_id}` | 获取任务结果 |

## 📊 使用示例

### 1. 创建任务配置

创建一个JSON文件定义你的数据处理流程：

```json
{
  "dag_id": "employee_analysis",
  "description": "员工数据分析流程",
  "nodes": [
    {
      "node_id": "read_employee_data",
      "operator_type": "data_input",
      "parameters": {
        "file_type": "csv",
        "file_path": "data/employees.csv"
      }
    },
    {
      "node_id": "analyze_salary",
      "operator_type": "data_analysis",
      "parameters": {
        "analysis_type": "groupby",
        "groupby_column": "department",
        "agg_functions": {"salary": "mean"}
      },
      "upstream_task_ids": ["read_employee_data"]
    }
  ]
}
```

### 2. 提交任务

```bash
curl -X POST "http://localhost:8000/api/v1/tasks/submit" \
  -H "Content-Type: application/json" \
  -d @your_config.json
```

### 3. 查询任务状态

```bash
curl "http://localhost:8000/api/v1/tasks/{task_id}/status"
```

### 4. 获取结果

```bash
curl "http://localhost:8000/api/v1/results/task/{task_id}"
```

## 📁 示例文件

在 [examples/](examples/) 目录中提供了多个示例配置：

- `employee_analysis.json` - 员工综合数据分析
- `data_cleaning.json` - 数据清洗示例
- `transformation_example.json` - 数据转换示例
- 更多示例请查看 [examples/README.md](examples/README.md)

## ⚙️ 配置项

主要配置项可以在 [app/core/config.py](app/core/config.py) 中找到：

- `API_V1_STR`: API前缀，默认为 `/api/v1`
- `HOST`: 服务监听地址，默认为 `0.0.0.0`
- `PORT`: 服务端口，默认为 `8000`
- `MAX_FILE_SIZE`: 最大文件大小限制
- `ALLOWED_FILE_TYPES`: 允许的文件类型
- `TASK_TIMEOUT`: 任务超时时间

## 🧪 测试

运行测试脚本验证服务功能：

```bash
python very_simple_test.py
```

## 🤝 贡献

欢迎提交Issue和Pull Request来改进这个项目！

## 📄 许可证

本项目采用MIT许可证 - 查看 [LICENSE](LICENSE) 文件了解更多详情。