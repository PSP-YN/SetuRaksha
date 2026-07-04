"""
Sentry Error Tracking
=====================
Integration with Sentry for error tracking and monitoring.
"""

import os
from sentry_sdk import init
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

def init_sentry():
    """Initialize Sentry SDK for error tracking."""
    sentry_dsn = os.getenv("SENTRY_DSN")
    
    if sentry_dsn:
        init(
            dsn=sentry_dsn,
            integrations=[
                FastApiIntegration(),
                SqlalchemyIntegration(),
            ],
            environment=os.getenv("SENTRY_ENVIRONMENT", "production"),
            traces_sample_rate=0.1,  # 10% of transactions for performance monitoring
            profiles_sample_rate=0.1,  # 10% of profiles for performance profiling
            send_default_pii=False,  # Don't send personally identifiable information
        )
        return True
    return False
