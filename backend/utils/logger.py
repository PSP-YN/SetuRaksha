"""
Structured Logging Configuration
==================================
Centralized logging setup for SetuRaksha backend.
"""

import logging
import sys
import os
import json
from logging.handlers import RotatingFileHandler
from datetime import datetime
from typing import Dict, Any

def setup_logger(name: str = "seturaksha", level: str = None) -> logging.Logger:
    """Set up structured logger with console and file handlers."""
    
    log_level = level or os.getenv("LOG_LEVEL", "INFO").upper()
    
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, log_level, logging.INFO))
    
    # Avoid duplicate handlers
    if logger.handlers:
        return logger
    
    # Console handler with colors
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level, logging.INFO))
    
    # File handler with rotation
    log_dir = os.getenv("LOG_DIR", "./logs")
    os.makedirs(log_dir, exist_ok=True)
    file_handler = RotatingFileHandler(
        f"{log_dir}/api.log",
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(getattr(logging, log_level, logging.INFO))
    
    # Audit log file handler
    audit_handler = RotatingFileHandler(
        f"{log_dir}/audit.log",
        maxBytes=10*1024*1024,  # 10MB
        backupCount=10,
        encoding='utf-8'
    )
    audit_handler.setLevel(logging.INFO)
    
    # Structured format
    formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    console_handler.setFormatter(formatter)
    file_handler.setFormatter(formatter)
    audit_handler.setFormatter(formatter)
    
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    # Separate audit logger
    audit_logger = logging.getLogger("seturaksha.audit")
    audit_logger.setLevel(logging.INFO)
    audit_logger.addHandler(audit_handler)
    
    return logger

# Create default logger
logger = setup_logger()
audit_logger = logging.getLogger("seturaksha.audit")

def log_request(method: str, path: str, status_code: int, duration_ms: float):
    """Log HTTP request details."""
    logger.info(
        f"REQUEST | {method} {path} | Status: {status_code} | Duration: {duration_ms:.2f}ms"
    )

def log_error(error: Exception, context: dict = None):
    """Log error with context."""
    logger.error(
        f"ERROR | {type(error).__name__}: {str(error)} | Context: {context or {}}"
    )

def log_audit(user_id: str, action: str, resource: str, details: dict = None):
    """Log audit event for security compliance."""
    audit_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "user_id": user_id,
        "action": action,
        "resource": resource,
        "details": details or {},
        "ip_address": details.get("ip_address") if details else None,
        "user_agent": details.get("user_agent") if details else None
    }
    audit_logger.info(json.dumps(audit_entry))
