"""文件相关API端点"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
import structlog
import uuid
from pathlib import Path
from typing import List, Optional
import shutil
import aiofiles
from datetime import datetime

from app.schemas import FileUploadResponse, FileListResponse
from app.core.config import settings

logger = structlog.get_logger()
router = APIRouter()

# 文件存储目录
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    task_id: Optional[str] = Form(None)
):
    """上传文件"""
    try:
        # 验证文件类型
        file_extension = Path(file.filename).suffix.lower()
        if file_extension not in settings.ALLOWED_FILE_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"File type {file_extension} not allowed. Allowed types: {settings.ALLOWED_FILE_TYPES}"
            )
        
        # 生成文件ID
        file_id = str(uuid.uuid4())
        
        # 构建文件路径
        file_extension = Path(file.filename).suffix
        unique_filename = f"{file_id}{file_extension}"
        file_path = UPLOAD_DIR / unique_filename
        
        # 检查文件大小
        file_size = 0
        async with aiofiles.open(file_path, 'wb') as f:
            while True:
                chunk = await file.read(1024 * 1024)  # 1MB chunks
                if not chunk:
                    break
                file_size += len(chunk)
                
                if file_size > settings.MAX_FILE_SIZE:
                    # 删除已上传的部分
                    if file_path.exists():
                        file_path.unlink()
                    raise HTTPException(
                        status_code=413,
                        detail=f"File too large. Maximum size: {settings.MAX_FILE_SIZE} bytes"
                    )
                
                await f.write(chunk)
        
        # 创建响应
        response = FileUploadResponse(
            file_id=file_id,
            filename=file.filename,
            file_path=str(file_path),
            file_size=file_size,
            upload_time=datetime.now(),
            file_type=file_extension
        )
        
        logger.info("File uploaded successfully", 
                   file_id=file_id, 
                   filename=file.filename,
                   size=file_size)
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("File upload failed", filename=file.filename, error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"File upload failed: {str(e)}"
        )


@router.get("/list", response_model=FileListResponse)
async def list_files(
    file_type: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    """获取文件列表"""
    try:
        files = []
        total_size = 0
        
        for file_path in UPLOAD_DIR.iterdir():
            if file_path.is_file():
                # 过滤文件类型
                if file_type and file_path.suffix.lower() != file_type.lower():
                    continue
                
                # 读取文件信息
                stat = file_path.stat()
                file_id = file_path.stem  # 移除扩展名作为ID
                
                file_info = FileUploadResponse(
                    file_id=file_id,
                    filename=file_path.name,
                    file_path=str(file_path),
                    file_size=stat.st_size,
                    upload_time=datetime.fromtimestamp(stat.st_mtime),
                    file_type=file_path.suffix
                )
                
                files.append(file_info)
                total_size += stat.st_size
        
        # 分页
        files = files[offset:offset + limit]
        
        response = FileListResponse(
            files=files,
            total_files=len(files),
            total_size=total_size
        )
        
        return response
        
    except Exception as e:
        logger.error("Failed to list files", error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list files: {str(e)}"
        )


@router.get("/{file_id}/info")
async def get_file_info(file_id: str):
    """获取文件信息"""
    try:
        # 查找文件
        for file_path in UPLOAD_DIR.iterdir():
            if file_path.is_file() and file_path.stem == file_id:
                stat = file_path.stat()
                
                return {
                    "file_id": file_id,
                    "filename": file_path.name,
                    "file_path": str(file_path),
                    "file_size": stat.st_size,
                    "file_type": file_path.suffix,
                    "created_at": datetime.fromtimestamp(stat.st_ctime),
                    "modified_at": datetime.fromtimestamp(stat.st_mtime),
                    "exists": True
                }
        
        raise HTTPException(status_code=404, detail="File not found")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get file info", file_id=file_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get file info: {str(e)}"
        )


@router.delete("/{file_id}")
async def delete_file(file_id: str):
    """删除文件"""
    try:
        # 查找并删除文件
        for file_path in UPLOAD_DIR.iterdir():
            if file_path.is_file() and file_path.stem == file_id:
                file_path.unlink()
                
                logger.info("File deleted", file_id=file_id, filename=file_path.name)
                return {"message": "File deleted successfully", "file_id": file_id}
        
        raise HTTPException(status_code=404, detail="File not found")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete file", file_id=file_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete file: {str(e)}"
        )


@router.post("/batch/upload")
async def batch_upload_files(files: List[UploadFile] = File(...)):
    """批量上传文件"""
    try:
        uploaded_files = []
        
        for file in files:
            # 验证文件类型
            file_extension = Path(file.filename).suffix.lower()
            if file_extension not in settings.ALLOWED_FILE_TYPES:
                continue  # 跳过不支持的文件类型
            
            # 生成文件ID
            file_id = str(uuid.uuid4())
            file_extension = Path(file.filename).suffix
            unique_filename = f"{file_id}{file_extension}"
            file_path = UPLOAD_DIR / unique_filename
            
            # 保存文件
            async with aiofiles.open(file_path, 'wb') as f:
                content = await file.read()
                await f.write(content)
            
            file_info = FileUploadResponse(
                file_id=file_id,
                filename=file.filename,
                file_path=str(file_path),
                file_size=len(content),
                upload_time=datetime.now(),
                file_type=file_extension
            )
            
            uploaded_files.append(file_info)
        
        logger.info("Batch upload completed", count=len(uploaded_files))
        
        return {
            "message": "Batch upload completed",
            "uploaded_files": uploaded_files,
            "total_uploaded": len(uploaded_files)
        }
        
    except Exception as e:
        logger.error("Batch upload failed", error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Batch upload failed: {str(e)}"
        )


@router.get("/validate/structure")
async def validate_file_structure(file_id: str):
    """验证文件结构"""
    try:
        # 查找文件
        file_path = None
        for path in UPLOAD_DIR.iterdir():
            if path.is_file() and path.stem == file_id:
                file_path = path
                break
        
        if not file_path:
            raise HTTPException(status_code=404, detail="File not found")
        
        # 读取文件头几行来验证结构
        import pandas as pd
        
        if file_path.suffix.lower() == '.csv':
            df = pd.read_csv(file_path, nrows=5)
        elif file_path.suffix.lower() in ['.xlsx', '.xls']:
            df = pd.read_excel(file_path, nrows=5)
        else:
            return {"message": "File type not supported for structure validation"}
        
        return {
            "file_id": file_id,
            "columns": list(df.columns),
            "dtypes": df.dtypes.astype(str).to_dict(),
            "shape": df.shape,
            "sample_data": df.head(3).to_dict("records")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("File structure validation failed", file_id=file_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"File structure validation failed: {str(e)}"
        )