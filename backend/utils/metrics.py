"""
Prometheus Metrics
==================
Custom metrics for monitoring SetuRaksha application.
"""

from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from fastapi import Response
from utils.logger import logger

# HTTP request metrics
http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

http_request_duration = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration',
    ['method', 'endpoint']
)

# Database metrics
neo4j_queries_total = Counter(
    'neo4j_queries_total',
    'Total Neo4j queries',
    ['operation', 'status']
)

neo4j_query_duration = Histogram(
    'neo4j_query_duration_seconds',
    'Neo4j query duration',
    ['operation']
)

# Cache metrics
cache_hits_total = Counter(
    'cache_hits_total',
    'Total cache hits',
    ['resource']
)

cache_misses_total = Counter(
    'cache_misses_total',
    'Total cache misses',
    ['resource']
)

# Authentication metrics
auth_attempts_total = Counter(
    'auth_attempts_total',
    'Total authentication attempts',
    ['method', 'status']
)

# Business metrics
active_users = Gauge(
    'active_users',
    'Number of active users'
)

alerts_processed_total = Counter(
    'alerts_processed_total',
    'Total alerts processed',
    ['action']
)

identity_score_avg = Gauge(
    'identity_score_avg',
    'Average identity score'
)

def get_metrics():
    """Generate Prometheus metrics."""
    try:
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
    except Exception as e:
        logger.error(f"Failed to generate metrics: {e}")
        return Response(content="Error generating metrics", status_code=500)
