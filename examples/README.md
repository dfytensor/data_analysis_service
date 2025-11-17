# 数据分析服务示例

本目录包含数据分析服务的示例配置文件和使用方法。

## 示例文件说明

### 1. employee_analysis.json - 员工数据分析示例

**功能**: 综合分析员工信息和销售数据
- 读取员工基本信息和销售数据
- 按部门统计薪资和绩效
- 合并员工和销售数据
- 筛选高绩效员工
- 保存分析结果

**使用方法**:
```bash
curl -X POST "http://localhost:8000/api/v1/tasks/submit" \
  -H "Content-Type: application/json" \
  -d @examples/employee_analysis.json
```

### 2. data_cleaning.json - 数据清洗转换示例

**功能**: 演示数据清洗和基础转换操作
- 读取员工数据
- 处理缺失值
- 数据类型转换
- 添加分类字段
- 数据筛选和排序
- 保存清洗结果

**使用方法**:
```bash
curl -X POST "http://localhost:8000/api/v1/tasks/submit" \
  -H "Content-Type: application/json" \
  -d @examples/data_cleaning.json
```

## 测试数据

- `sample_employees.csv`: 员工基本信息（15名员工）
- `sample_sales.csv`: 销售数据（各部门员工的销售记录）

## 快速开始

1. 启动服务:
```bash
cd data_analysis_service
pip install -r requirements.txt
uvicorn main:app --reload
```

2. 访问API文档: http://localhost:8000/docs

3. 运行示例任务:
```bash
# 运行员工分析
curl -X POST "http://localhost:8000/api/v1/tasks/submit" \
  -H "Content-Type: application/json" \
  -d @examples/employee_analysis.json
```

4. 查看任务状态:
```bash
curl "http://localhost:8000/api/v1/tasks/{task_id}"
```

## 输出文件

运行示例后，结果将保存在:
- `data/analysis_results.csv` - 部门销售统计
- `data/cleaned_employees.csv` - 清洗后的员工数据

## 注意事项

- 确保在服务根目录下运行
- 输入文件路径相对于服务根目录
- 输出文件会自动创建在指定目录
- 支持并发执行多个任务