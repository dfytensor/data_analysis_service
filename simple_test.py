#!/usr/bin/env python3
"""
简单测试导入
"""

try:
    print("Testing imports...")
    
    # 测试基本导入
    import structlog
    print("✓ structlog imported")
    
    import uvicorn
    print("✓ uvicorn imported")
    
    from fastapi import FastAPI
    print("✓ FastAPI imported")
    
    from app.core.config import settings
    print("✓ config imported")
    
    from app.core.logging import setup_logging
    print("✓ logging imported")
    
    from app.api.v1.api import api_router
    print("✓ api_router imported")
    
    print("All imports successful!")
    
    # 测试启动
    setup_logging()
    print("Logging setup complete!")
    
except Exception as e:
    print(f"Import error: {e}")
    import traceback
    traceback.print_exc()