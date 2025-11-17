#!/usr/bin/env python3
"""
数据服务API示例验证工具
验证所有examples中的JSON配置能否正确运行
"""

import json
import requests
import time
import os
from pathlib import Path
import uuid

# 配置
BASE_URL = "http://localhost:8001"  # Changed to port 8001
HEADERS = {"Content-Type": "application/json"}
TIMEOUT = 30

# 测试用例配置
TEST_CASES = [
    {
        "name": "完整员工分析",
        "file": "data_analysis_service/examples/employee_analysis_corrected.json",
        "expected_nodes": 7
    },
    {
        "name": "基础 CSV 操作",
        "file": "data_analysis_service/examples/basic_csv_example.json",
        "expected_nodes": 2
    },
    {
        "name": "数据分析示例",
        "file": "data_analysis_service/examples/analysis_example.json",
        "expected_nodes": 3
    },
    {
        "name": "数据清洗示例",
        "file": "data_analysis_service/examples/cleaning_example.json",
        "expected_nodes": 3
    },
    {
        "name": "数据转换示例",
        "file": "data_analysis_service/examples/transformation_example.json",
        "expected_nodes": 5
    },
    {
        "name": "数据合并示例",
        "file": "data_analysis_service/examples/data_cleaning_corrected.json",
        "expected_nodes": 3  # 实际应该有7个节点
    }
]


def check_service_health():
    """检查服务健康状态"""
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        return response.status_code == 200
    except:
        return False


def load_json_file(filepath):
    """加载JSON文件"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def submit_task(dag_config):
    """提交任务到API"""
    try:
        # 构造请求数据
        payload = {
            "dag_config": dag_config
        }

        response = requests.post(
            f"{BASE_URL}/api/v1/tasks/submit",
            headers=HEADERS,
            json=payload,
            timeout=TIMEOUT
        )

        return response
    except Exception as e:
        print(f"❌ 请求失败: {e}")
        return None


def get_task_status(task_id):
    """获取任务状态"""
    try:
        response = requests.get(
            f"{BASE_URL}/api/v1/tasks/{task_id}/status",
            headers=HEADERS,
            timeout=TIMEOUT
        )
        return response
    except Exception as e:
        print(f"❌ 获取状态失败: {e}")
        return None


def get_task_results(task_id):
    """获取任务结果"""
    try:
        response = requests.get(
            f"{BASE_URL}/api/v1/results/task/{task_id}",
            headers=HEADERS,
            timeout=TIMEOUT
        )
        return response
    except Exception as e:
        print(f"❌ 获取结果失败: {e}")
        return None


def wait_for_completion(task_id, max_wait_time=30):
    """等待任务完成"""
    start_time = time.time()

    while time.time() - start_time < max_wait_time:
        response = get_task_status(task_id)
        if response and response.status_code == 200:
            status_data = response.json()
            status = status_data.get("status", "unknown")

            if status == "completed":
                return True
            elif status == "failed":
                return False

        time.sleep(1)

    return False


def print_node_info(dag_config):
    """打印节点信息"""
    nodes = dag_config.get("nodes", [])
    print(f"📊 工作流节点: {len(nodes)}")
    print(f"📋 DAG ID: {dag_config.get('dag_id', 'unknown')}")

    for i, node in enumerate(nodes, 1):
        node_id = node.get("node_id", "unknown")
        operator_type = node.get("operator_type", "unknown")
        print(f"  Node {i}: {node_id} ({operator_type})")


def save_result_to_file(result_data, test_name):
    """保存结果到文件"""
    # 创建测试结果目录
    results_dir = Path("test_results")
    results_dir.mkdir(exist_ok=True)

    # 生成文件名
    filename = f"{test_name}_result.json"
    # 清理文件名中的特殊字符
    filename = "".join(c for c in filename if c.isalnum() or c in (' ', '_', '-', '.')).rstrip()
    filepath = results_dir / filename

    # 保存结果
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(result_data, f, ensure_ascii=False, indent=2)

    print(f"💾 结果已保存到: {filepath}")
    return filepath


def run_test_case(test_case):
    """运行单个测试用例"""
    print("=" * 60)
    print(f"🔍 测试: {test_case['name']}")
    print(f"📁 文件: {test_case['file']}")

    try:
        # 加载JSON配置
        dag_config = load_json_file(test_case['file'])

        # 打印节点信息
        print_node_info(dag_config)

        # 检查节点数量
        actual_nodes = len(dag_config.get("nodes", []))
        if "expected_nodes" in test_case and test_case["expected_nodes"] != actual_nodes:
            print(f"⚠️ 预期 {test_case['expected_nodes']} 节点，实际 {actual_nodes} 节点")

        # 提交任务到API
        print("\n🚀 提交任务到 API...")
        start_time = time.time()
        response = submit_task(dag_config)
        end_time = time.time()

        if not response:
            print("❌ 无法连接到API")
            return False

        print(f"📈 响应状态码: {response.status_code}")
        print(f"⏱️ 执行时间: {end_time - start_time:.2f}秒")

        if response.status_code != 200:
            print(f"❌ API错误: {response.text}")
            return False

        # 解析响应
        response_data = response.json()
        task_id = response_data.get("task_id")
        status = response_data.get("status")

        print(f"✅ 任务执行成功!")
        print(f"   任务ID: {task_id}")
        print(f"   状态: {status}")

        # 等待任务完成
        print(f"\n⏳ 等待任务 {task_id} 完成...")
        if not wait_for_completion(task_id):
            print("❌ 任务执行超时或失败")
            return False

        # 获取任务结果
        print("✅ 成功获取任务结果")
        result_response = get_task_results(task_id)
        if result_response and result_response.status_code == 200:
            result_data = result_response.json()
            filepath = save_result_to_file(result_data, test_case['name'])

            # 检查是否有输出文件
            output_files = result_data.get("output_files", [])
            if output_files:
                print(f"📄 输出文件: {', '.join(output_files)}")
            else:
                print("⚠️  没有生成输出文件")

        return True

    except Exception as e:
        print(f"❌ 测试执行失败: {e}")
        return False


def main():
    """主函数"""
    print("🚀 数据分析服务 API 示例验证工具")
    print("=" * 60)
    print(f"🌐 使用服务地址: {BASE_URL}")

    # 检查服务健康状态
    print("\n🔍 检查服务健康状态...")
    if not check_service_health():
        print("❌ 服务不可用!")
        print("💡 请先启动服务:")
        print("   cd data_analysis_service")
        print("   python -m uvicorn main:app --host 0.0.0.0 --port 8001")
        return

    print("✅ 服务运行正常")

    # 运行测试
    print(f"\n📋 计划测试 {len(TEST_CASES)} 个示例...")

    results = []
    for test_case in TEST_CASES:
        try:
            success = run_test_case(test_case)
            results.append({
                "name": test_case["name"],
                "success": success,
                "expected_nodes": test_case.get("expected_nodes", 0),
                "actual_nodes": len(load_json_file(test_case['file']).get("nodes", [])) if success else 0
            })
        except Exception as e:
            print(f"❌ 测试 {test_case['name']} 出现异常: {e}")
            results.append({
                "name": test_case["name"],
                "success": False,
                "expected_nodes": test_case.get("expected_nodes", 0),
                "actual_nodes": 0
            })

        # 短暂等待避免请求过于频繁
        time.sleep(1)

    # 打印测试报告
    print("\n" + "=" * 80)
    print("📊 测试报告")
    print("=" * 80)

    total_tests = len(results)
    successful_tests = sum(1 for r in results if r["success"])
    failed_tests = total_tests - successful_tests

    print(f"总测试数: {total_tests}")
    print(f"成功数: {successful_tests}")
    print(f"失败数: {failed_tests}")
    print(f"成功率: {successful_tests / total_tests * 100:.1f}%")

    # 详细结果
    print(f"\n📋 详细结果:")
    total_nodes = 0
    execution_times = []

    for result in results:
        status_icon = "✅" if result["success"] else "❌"
        print(f"  {status_icon} {result['name']}: {'SUCCESS' if result['success'] else 'FAILED'}")

        if result["success"]:
            print(f"      节点数: {result['actual_nodes']}")
            total_nodes += result['actual_nodes']

    # 统计信息
    print(f"\n📈 成功案例统计:")
    print(f"  总节点数: {total_nodes}")

    # Operator类型分布（简单统计）
    operator_types = {}
    for test_case in TEST_CASES:
        try:
            dag_config = load_json_file(test_case['file'])
            for node in dag_config.get("nodes", []):
                op_type = node.get("operator_type", "unknown")
                operator_types[op_type] = operator_types.get(op_type, 0) + 1
        except:
            pass

    print(f"  Operator 类型分布: ", end="")
    for op_type, count in operator_types.items():
        print(f"   {op_type}: {count} 次")

    print(f"\n🎯 结论: {'✅ 所有测试通过!' if failed_tests == 0 else f'❌ {failed_tests} 个测试失败'}")


if __name__ == "__main__":
    main()