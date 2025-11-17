"""通知和监控机制"""

from typing import Any, Dict, List, Optional, Callable
from enum import Enum
from datetime import datetime
import structlog
import asyncio
import json
from dataclasses import dataclass
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from app.core.error_handling import ErrorInfo, ErrorLevel, ErrorCategory

logger = structlog.get_logger()


class NotificationLevel(Enum):
    """通知级别"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class NotificationChannel(Enum):
    """通知渠道"""
    EMAIL = "email"
    WEBHOOK = "webhook"
    SLACK = "slack"
    LOG = "log"
    WEBSOCKET = "websocket"


@dataclass
class Notification:
    """通知对象"""
    id: str
    level: NotificationLevel
    channel: NotificationChannel
    title: str
    message: str
    data: Dict[str, Any]
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class NotificationManager:
    """通知管理器"""
    
    def __init__(self):
        self.notification_handlers: Dict[NotificationChannel, Callable] = {}
        self.webhook_urls: Dict[str, str] = {}
        self.email_configs: Dict[str, Dict[str, str]] = {}
        self.slack_configs: Dict[str, str] = {}
        self.notification_history: List[Notification] = []
        self.rate_limiter: Dict[str, datetime] = {}  # 用于限制通知频率
    
    def register_email_handler(self, config: Dict[str, str]):
        """注册邮件处理器"""
        self.email_configs["default"] = config
        self.notification_handlers[NotificationChannel.EMAIL] = self._send_email
    
    def register_webhook_handler(self, name: str, url: str):
        """注册Webhook处理器"""
        self.webhook_urls[name] = url
        self.notification_handlers[NotificationChannel.WEBHOOK] = self._send_webhook
    
    def register_slack_handler(self, webhook_url: str):
        """注册Slack处理器"""
        self.slack_configs["default"] = webhook_url
        self.notification_handlers[NotificationChannel.SLACK] = self._send_slack
    
    def register_log_handler(self):
        """注册日志处理器"""
        self.notification_handlers[NotificationChannel.LOG] = self._send_log
    
    async def send_notification(
        self,
        level: NotificationLevel,
        channel: NotificationChannel,
        title: str,
        message: str,
        data: Optional[Dict[str, Any]] = None,
        rate_limit_minutes: int = 5
    ) -> bool:
        """发送通知"""
        
        try:
            # 检查频率限制
            rate_key = f"{channel.value}_{title}"
            current_time = datetime.now()
            
            if rate_key in self.rate_limiter:
                last_notification = self.rate_limiter[rate_key]
                time_diff = (current_time - last_notification).total_seconds() / 60
                if time_diff < rate_limit_minutes:
                    logger.info(
                        "Notification rate limited",
                        channel=channel.value,
                        title=title,
                        last_notification=last_notification.isoformat()
                    )
                    return False
            
            # 创建通知对象
            notification = Notification(
                id=f"notif_{current_time.timestamp()}",
                level=level,
                channel=channel,
                title=title,
                message=message,
                data=data or {}
            )
            
            # 更新频率限制
            self.rate_limiter[rate_key] = current_time
            
            # 发送通知
            if channel in self.notification_handlers:
                success = await self.notification_handlers[channel](notification)
                if success:
                    self.notification_history.append(notification)
                    logger.info("Notification sent successfully", 
                              channel=channel.value, 
                              level=level.value)
                    return True
            else:
                logger.warning(f"No handler registered for channel: {channel.value}")
                return False
                
        except Exception as e:
            logger.error("Failed to send notification", 
                        channel=channel.value, 
                        error=str(e))
            return False
    
    async def _send_email(self, notification: Notification) -> bool:
        """发送邮件通知"""
        try:
            if "default" not in self.email_configs:
                logger.warning("No email configuration found")
                return False
            
            config = self.email_configs["default"]
            
            msg = MIMEMultipart()
            msg['From'] = config["from_email"]
            msg['To'] = config["to_email"]
            msg['Subject'] = f"[{notification.level.value.upper()}] {notification.title}"
            
            # 创建邮件内容
            body = f"""
            通知级别: {notification.level.value}
            通知时间: {notification.timestamp.isoformat()}
            
            通知内容:
            {notification.message}
            
            详细信息:
            {json.dumps(notification.data, indent=2, ensure_ascii=False)}
            """
            
            msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            # 发送邮件
            server = smtplib.SMTP(config["smtp_server"], int(config["smtp_port"]))
            server.starttls()
            server.login(config["username"], config["password"])
            server.send_message(msg)
            server.quit()
            
            return True
            
        except Exception as e:
            logger.error("Failed to send email notification", error=str(e))
            return False
    
    async def _send_webhook(self, notification: Notification) -> bool:
        """发送Webhook通知"""
        try:
            import aiohttp
            
            webhook_data = {
                "level": notification.level.value,
                "title": notification.title,
                "message": notification.message,
                "timestamp": notification.timestamp.isoformat(),
                "data": notification.data
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.webhook_urls.get("default"),
                    json=webhook_data,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    return response.status == 200
                    
        except Exception as e:
            logger.error("Failed to send webhook notification", error=str(e))
            return False
    
    async def _send_slack(self, notification: Notification) -> bool:
        """发送Slack通知"""
        try:
            import aiohttp
            
            webhook_data = {
                "text": f"*{notification.title}*",
                "attachments": [
                    {
                        "color": self._get_slack_color(notification.level),
                        "fields": [
                            {
                                "title": "Level",
                                "value": notification.level.value,
                                "short": True
                            },
                            {
                                "title": "Time",
                                "value": notification.timestamp.isoformat(),
                                "short": True
                            },
                            {
                                "title": "Message",
                                "value": notification.message,
                                "short": False
                            },
                            {
                                "title": "Data",
                                "value": "```json\n" + json.dumps(notification.data, indent=2) + "\n```",
                                "short": False
                            }
                        ]
                    }
                ]
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.slack_configs["default"],
                    json=webhook_data,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    return response.status == 200
                    
        except Exception as e:
            logger.error("Failed to send Slack notification", error=str(e))
            return False
    
    async def _send_log(self, notification: Notification) -> bool:
        """发送日志通知"""
        try:
            log_data = {
                "notification_id": notification.id,
                "level": notification.level.value,
                "title": notification.title,
                "message": notification.message,
                "timestamp": notification.timestamp.isoformat(),
                "data": notification.data
            }
            
            if notification.level == NotificationLevel.CRITICAL:
                logger.critical("Critical notification", **log_data)
            elif notification.level == NotificationLevel.ERROR:
                logger.error("Error notification", **log_data)
            elif notification.level == NotificationLevel.WARNING:
                logger.warning("Warning notification", **log_data)
            else:
                logger.info("Info notification", **log_data)
            
            return True
            
        except Exception as e:
            logger.error("Failed to send log notification", error=str(e))
            return False
    
    def _get_slack_color(self, level: NotificationLevel) -> str:
        """获取Slack消息颜色"""
        colors = {
            NotificationLevel.CRITICAL: "danger",
            NotificationLevel.ERROR: "danger",
            NotificationLevel.WARNING: "warning",
            NotificationLevel.INFO: "good"
        }
        return colors.get(level, "good")
    
    async def notify_error(
        self,
        error_info: ErrorInfo,
        channels: List[NotificationChannel] = None
    ):
        """基于错误信息发送通知"""
        if channels is None:
            channels = [NotificationChannel.LOG]
        
        level_mapping = {
            ErrorLevel.CRITICAL: NotificationLevel.CRITICAL,
            ErrorLevel.ERROR: NotificationLevel.ERROR,
            ErrorLevel.WARNING: NotificationLevel.WARNING,
            ErrorLevel.INFO: NotificationLevel.INFO
        }
        
        notification_level = level_mapping.get(error_info.level, NotificationLevel.INFO)
        
        title = f"Error: {error_info.message}"
        message = f"Error ID: {error_info.error_id}\n"
        message += f"Category: {error_info.category.value}\n"
        message += f"Level: {error_info.level.value}\n"
        message += f"Time: {error_info.timestamp.isoformat()}\n"
        message += f"Details: {json.dumps(error_info.details, ensure_ascii=False)}"
        
        for channel in channels:
            await self.send_notification(
                level=notification_level,
                channel=channel,
                title=title,
                message=message,
                data={
                    "error_id": error_info.error_id,
                    "category": error_info.category.value,
                    "level": error_info.level.value,
                    "details": error_info.details,
                    "context": error_info.context
                }
            )
    
    async def notify_task_status(
        self,
        task_id: str,
        status: str,
        message: str,
        data: Optional[Dict[str, Any]] = None
    ):
        """通知任务状态变更"""
        level_map = {
            "completed": NotificationLevel.INFO,
            "failed": NotificationLevel.ERROR,
            "cancelled": NotificationLevel.WARNING,
            "started": NotificationLevel.INFO
        }
        
        level = level_map.get(status.lower(), NotificationLevel.INFO)
        
        await self.send_notification(
            level=level,
            channel=NotificationChannel.LOG,
            title=f"Task {status.title()}: {task_id}",
            message=message,
            data={
                "task_id": task_id,
                "status": status,
                **(data or {})
            },
            rate_limit_minutes=2
        )
    
    async def notify_system_health(
        self,
        health_status: str,
        details: Dict[str, Any]
    ):
        """通知系统健康状态"""
        level_map = {
            "healthy": NotificationLevel.INFO,
            "degraded": NotificationLevel.WARNING,
            "unhealthy": NotificationLevel.ERROR
        }
        
        level = level_map.get(health_status.lower(), NotificationLevel.INFO)
        
        await self.send_notification(
            level=level,
            channel=NotificationChannel.LOG,
            title=f"System Health: {health_status.title()}",
            message=f"System health status changed to {health_status}",
            data=details,
            rate_limit_minutes=10
        )
    
    def get_notification_history(
        self,
        level: Optional[NotificationLevel] = None,
        channel: Optional[NotificationChannel] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """获取通知历史"""
        notifications = self.notification_history
        
        if level:
            notifications = [n for n in notifications if n.level == level]
        
        if channel:
            notifications = [n for n in notifications if n.channel == channel]
        
        # 按时间倒序排列
        notifications = sorted(notifications, key=lambda x: x.timestamp, reverse=True)
        
        return [n.__dict__ for n in notifications[:limit]]
    
    def clear_old_notifications(self, older_than_hours: int = 24):
        """清理旧通知"""
        current_time = datetime.now()
        
        self.notification_history = [
            n for n in self.notification_history
            if (current_time - n.timestamp).total_seconds() / 3600 < older_than_hours
        ]
        
        # 清理频率限制
        keys_to_remove = []
        for key, last_time in self.rate_limiter.items():
            if (current_time - last_time).total_seconds() / 3600 > older_than_hours:
                keys_to_remove.append(key)
        
        for key in keys_to_remove:
            del self.rate_limiter[key]
        
        logger.info("Cleaned up old notifications", 
                   removed_count=len(keys_to_remove))


# 全局通知管理器实例
notification_manager = NotificationManager()

# 注册默认的日志处理器
notification_manager.register_log_handler()


# 通知助手函数
async def send_error_notification(error_info: ErrorInfo):
    """发送错误通知的助手函数"""
    await notification_manager.notify_error(error_info)


async def send_task_notification(task_id: str, status: str, message: str):
    """发送任务通知的助手函数"""
    await notification_manager.notify_task_status(task_id, status, message)


async def send_health_notification(health_status: str, details: Dict[str, Any]):
    """发送健康状态通知的助手函数"""
    await notification_manager.notify_system_health(health_status, details)