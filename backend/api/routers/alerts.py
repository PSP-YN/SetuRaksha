"""
Alerts Router
=============
API endpoints for managing security alerts and notifications.
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field, validator
from typing import List, Optional
from datetime import datetime
import re
from auth.jwt_handler import get_current_user
from utils.logger import logger

router = APIRouter()

class Alert(BaseModel):
    id: int = Field(..., ge=1)
    timestamp: str
    event_type: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, max_length=1000)
    category: str = Field(..., regex=r"^(Login Activity|Financial|Data Breach|Reports|Security)$")
    status: str = Field(..., regex=r"^(Read|Unread|Dismissed)$")
    risk_level: str = Field(..., regex=r"^(SAFE|LOW|MEDIUM|HIGH|CRITICAL)$")
    action: str = Field(..., min_length=1, max_length=100)

    @validator('description', 'event_type')
    def sanitize_text(cls, v):
        """Sanitize text to prevent XSS."""
        return re.sub(r'[<>"\']', '', v)

# Mock data
MOCK_ALERTS = [
    {
        "id": 1,
        "timestamp": "2026-05-19 10:24:12",
        "event_type": "New Login from Unknown Device",
        "description": "A login attempt was detected from a new device in Mumbai, Maharashtra.",
        "category": "Login Activity",
        "status": "Unread",
        "risk_level": "MEDIUM",
        "action": "Review"
    },
    {
        "id": 2,
        "timestamp": "2026-05-18 15:45:05",
        "event_type": "Bank Account Linked to New UPI",
        "description": "Your HDFC Bank account was linked to a new UPI handle.",
        "category": "Financial",
        "status": "Unread",
        "risk_level": "LOW",
        "action": "Dismiss"
    },
    {
        "id": 3,
        "timestamp": "2026-05-17 08:30:11",
        "event_type": "Email Found in Data Breach",
        "description": "Your email address was found in a leaked credential database.",
        "category": "Data Breach",
        "status": "Read",
        "risk_level": "HIGH",
        "action": "Secure Now"
    },
    {
        "id": 4,
        "timestamp": "2026-05-15 07:15:44",
        "event_type": "Monthly Security Report Available",
        "description": "Your April 2026 identity protection report is ready to view.",
        "category": "Reports",
        "status": "Read",
        "risk_level": "LOW",
        "action": "View"
    },
]

@router.get("/", response_model=List[Alert])
async def get_alerts(risk_level: Optional[str] = None, status: Optional[str] = None, request: Request, current_user: dict = Depends(get_current_user)):
    """Get all alerts with optional filtering from Neo4j."""
    neo4j_client = request.app.state.neo4j_client
    
    if neo4j_client:
        try:
            # Build query with optional filters
            where_clauses = ["a.user_id = $user_id"]
            params = {"user_id": current_user["user_id"]}
            
            if risk_level:
                where_clauses.append("a.risk_level = $risk_level")
                params["risk_level"] = risk_level
            
            if status:
                where_clauses.append("a.status = $status")
                params["status"] = status
            
            query = f"""
            MATCH (a:Alert)
            WHERE {' AND '.join(where_clauses)}
            RETURN a.id as id, a.timestamp as timestamp, a.event_type as event_type,
                   a.description as description, a.category as category,
                   a.status as status, a.risk_level as risk_level, a.action as action
            ORDER BY a.timestamp DESC
            """
            result = neo4j_client.execute_query(query, params)
            
            if result:
                return [Alert(**alert) for alert in result]
        except Exception as e:
            logger.error(f"Neo4j query failed: {e}")
    
    # Fallback to mock data
    logger.warning("Using mock data for alerts")
    alerts = MOCK_ALERTS.copy()
    
    if risk_level:
        alerts = [a for a in alerts if a["risk_level"] == risk_level]
    
    if status:
        alerts = [a for a in alerts if a["status"] == status]
    
    return [Alert(**alert) for alert in alerts]

@router.get("/unread/count")
async def get_unread_count(request: Request, current_user: dict = Depends(get_current_user)):
    """Get count of unread alerts from Neo4j."""
    neo4j_client = request.app.state.neo4j_client
    
    if neo4j_client:
        try:
            query = """
            MATCH (a:Alert {user_id: $user_id, status: 'Unread'})
            RETURN count(a) as count
            """
            result = neo4j_client.execute_query(query, {"user_id": current_user["user_id"]})
            
            if result and len(result) > 0:
                return {"count": result[0]["count"]}
        except Exception as e:
            logger.error(f"Neo4j query failed: {e}")
    
    # Fallback to mock data
    logger.warning("Using mock data for unread count")
    count = len([a for a in MOCK_ALERTS if a["status"] == "Unread"])
    return {"count": count}

@router.patch("/{alert_id}/status")
async def update_alert_status(alert_id: int, status: str, request: Request, current_user: dict = Depends(get_current_user)):
    """Update alert status in Neo4j."""
    neo4j_client = request.app.state.neo4j_client
    
    if neo4j_client:
        try:
            query = """
            MATCH (a:Alert {id: $alert_id, user_id: $user_id})
            SET a.status = $status
            RETURN a
            """
            result = neo4j_client.execute_query(query, {
                "alert_id": alert_id,
                "user_id": current_user["user_id"],
                "status": status
            })
            
            if result:
                logger.info(f"Alert status updated: {alert_id} -> {status}")
                return {"status": "success", "message": "Alert status updated"}
        except Exception as e:
            logger.error(f"Neo4j query failed: {e}")
    
    # Fallback to mock data
    logger.warning("Using mock data for alert status update")
    for alert in MOCK_ALERTS:
        if alert["id"] == alert_id:
            alert["status"] = status
            return {"status": "success", "message": "Alert status updated"}
    
    raise HTTPException(status_code=404, detail="Alert not found")

@router.delete("/{alert_id}")
async def dismiss_alert(alert_id: int, request: Request, current_user: dict = Depends(get_current_user)):
    """Dismiss/delete an alert from Neo4j."""
    neo4j_client = request.app.state.neo4j_client
    
    if neo4j_client:
        try:
            query = """
            MATCH (a:Alert {id: $alert_id, user_id: $user_id})
            DELETE a
            """
            neo4j_client.execute_query(query, {
                "alert_id": alert_id,
                "user_id": current_user["user_id"]
            })
            logger.info(f"Alert dismissed: {alert_id}")
            return {"status": "success", "message": "Alert dismissed"}
        except Exception as e:
            logger.error(f"Neo4j query failed: {e}")
    
    # Fallback to mock data
    logger.warning("Using mock data for alert dismissal")
    global MOCK_ALERTS
    MOCK_ALERTS = [a for a in MOCK_ALERTS if a["id"] != alert_id]
    return {"status": "success", "message": "Alert dismissed"}
