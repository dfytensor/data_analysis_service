#!/usr/bin/env python3
"""
简单的启动测试脚本
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    print("Starting test...")
    
    # 测试导入
    print("Testing structlog import...")
    import structlog
    print("✓ structlog imported")
    
    print("Testing config import...")
    from app.core.config import settings
    print("✓ config imported")
    
    print("Testing logging import...")
    from app.core.logging import setup_logging
    print("✓ logging imported")
    
    print("Testing main import...")
    from main import app
    print("✓ main app imported")
    
    # 启动应用
    print("Starting uvicorn server...")
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()