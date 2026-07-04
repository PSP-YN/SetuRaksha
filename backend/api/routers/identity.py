"""
Identity Router
===============
API endpoints for managing digital identities and linked assets.
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field, validator
from typing import List, Optional
from datetime import datetime
import re
from auth.jwt_handler import get_current_user
from utils.logger import logger

router = APIRouter()

# Models with validation
class IdentityAsset(BaseModel):
    id: str = Field(..., min_length=1, max_length=100)
    type: str = Field(..., regex=r"^[A-Za-z\s]+$")
    identifier: str = Field(..., min_length=1, max_length=200)
    status: str = Field(..., regex=r"^(Verified|Active|Monitoring|Suspended)$")
    risk: str = Field(..., regex=r"^(SAFE|LOW|MEDIUM|HIGH|CRITICAL)$")

    @validator('identifier')
    def sanitize_identifier(cls, v):
        """Sanitize identifier to prevent XSS."""
        return re.sub(r'[<>"\']', '', v)

class IdentityScore(BaseModel):
    score: int = Field(..., ge=0, le=100)
    risk_level: str = Field(..., regex=r"^(SAFE|LOW|MEDIUM|HIGH|CRITICAL)$")
    last_updated: datetime
    factors: dict

class UserProfile(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., regex=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    phone: str = Field(..., regex=r'^\+?[1-9]\d{9,14}$')
    identity_score: int = Field(..., ge=0, le=100)
    verified_since: str = Field(..., min_length=1)
    plan: str = Field(..., regex=r'^(Basic|Shield Pro|Enterprise)$')

# Mock data (replace with database calls)
MOCK_ASSETS = [
    {"id": "aadhaar", "type": "Aadhaar", "identifier": "XXXX-XXXX-8921", "status": "Verified", "risk": "SAFE"},
    {"id": "pan", "type": "PAN Card", "identifier": "ABCDE****F", "status": "Verified", "risk": "SAFE"},
    {"id": "phone", "type": "Mobile SIM", "identifier": "+91 98210 44921", "status": "Active", "risk": "SAFE"},
    {"id": "bank", "type": "Bank Account", "identifier": "HDFC ...3891", "status": "Monitoring", "risk": "MEDIUM"},
    {"id": "email", "type": "Email", "identifier": "srinivas.p@gmail.com", "status": "Verified", "risk": "SAFE"},
    {"id": "upi", "type": "UPI Handle", "identifier": "srini@okhdfc", "status": "Active", "risk": "SAFE"},
]

MOCK_USER = {
    "name": "Srinivas P",
    "email": "srinivas.p@gmail.com",
    "phone": "+91 98210 44921",
    "identity_score": 82,
    "verified_since": "Jan 2024",
    "plan": "Shield Pro"
}

@router.get("/profile", response_model=UserProfile)
async def get_user_profile(request: Request, current_user: dict = Depends(get_current_user)):
    """Get current user profile from Neo4j."""
    neo4j_client = request.app.state.neo4j_client
    
    if neo4j_client:
        try:
            # Query Neo4j for user profile
            query = """
            MATCH (u:User {id: $user_id})
            RETURN u.name as name, u.email as email, u.phone as phone,
                   u.identity_score as identity_score, u.verified_since as verified_since,
                   u.plan as plan
            """
            result = neo4j_client.execute_query(query, {"user_id": current_user["user_id"]})
            
            if result and len(result) > 0:
                user_data = result[0]
                return UserProfile(**user_data)
        except Exception as e:
            logger.error(f"Neo4j query failed: {e}")
    
    # Fallback to mock data if Neo4j unavailable
    logger.warning("Using mock data for user profile")
    return UserProfile(**MOCK_USER)

@router.get("/assets", response_model=List[IdentityAsset])
async def get_identity_assets(request: Request, current_user: dict = Depends(get_current_user)):
    """Get all linked identity assets from Neo4j."""
    neo4j_client = request.app.state.neo4j_client
    
    if neo4j_client:
        try:
            # Query Neo4j for user's identity assets
            query = """
            MATCH (u:User {id: $user_id})-[:HAS_ASSET]->(a:IdentityAsset)
            RETURN a.id as id, a.type as type, a.identifier as identifier,
                   a.status as status, a.risk as risk
            """
            result = neo4j_client.execute_query(query, {"user_id": current_user["user_id"]})
            
            if result:
                return [IdentityAsset(**asset) for asset in result]
        except Exception as e:
            logger.error(f"Neo4j query failed: {e}")
    
    # Fallback to mock data
    logger.warning("Using mock data for identity assets")
    return [IdentityAsset(**asset) for asset in MOCK_ASSETS]

@router.get("/score", response_model=IdentityScore)
async def get_identity_score(request: Request, current_user: dict = Depends(get_current_user)):
    """Get current identity score and risk assessment from Neo4j."""
    neo4j_client = request.app.state.neo4j_client
    
    if neo4j_client:
        try:
            # Query Neo4j for identity score
            query = """
            MATCH (u:User {id: $user_id})
            RETURN u.identity_score as score, u.risk_level as risk_level,
                   u.last_updated as last_updated, u.risk_factors as factors
            """
            result = neo4j_client.execute_query(query, {"user_id": current_user["user_id"]})
            
            if result and len(result) > 0:
                score_data = result[0]
                return IdentityScore(**score_data)
        except Exception as e:
            logger.error(f"Neo4j query failed: {e}")
    
    # Fallback to mock data
    logger.warning("Using mock data for identity score")
    return IdentityScore(
        score=82,
        risk_level="LOW",
        last_updated=datetime.now(),
        factors={
            "breaches_found": 0,
            "linked_accounts": 7,
            "active_alerts": 2,
            "security_checks": "passed"
        }
    )

@router.post("/assets/link")
async def link_asset(asset: IdentityAsset, request: Request, current_user: dict = Depends(get_current_user)):
    """Link a new identity asset in Neo4j."""
    neo4j_client = request.app.state.neo4j_client
    
    if neo4j_client:
        try:
            # Create asset node and link to user
            query = """
            MATCH (u:User {id: $user_id})
            CREATE (a:IdentityAsset {
                id: $asset_id,
                type: $type,
                identifier: $identifier,
                status: $status,
                risk: $risk
            })
            CREATE (u)-[:HAS_ASSET]->(a)
            RETURN a
            """
            neo4j_client.execute_query(query, {
                "user_id": current_user["user_id"],
                "asset_id": asset.id,
                "type": asset.type,
                "identifier": asset.identifier,
                "status": asset.status,
                "risk": asset.risk
            })
            logger.info(f"Asset linked for user {current_user['user_id']}: {asset.id}")
            return {"status": "success", "message": "Asset linked successfully"}
        except Exception as e:
            logger.error(f"Neo4j query failed: {e}")
    
    # Fallback to mock data
    logger.warning("Using mock data for asset linking")
    MOCK_ASSETS.append(asset.dict())
    return {"status": "success", "message": "Asset linked successfully"}

@router.delete("/assets/{asset_id}")
async def unlink_asset(asset_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    """Unlink an identity asset from Neo4j."""
    neo4j_client = request.app.state.neo4j_client
    
    if neo4j_client:
        try:
            # Delete asset relationship
            query = """
            MATCH (u:User {id: $user_id})-[r:HAS_ASSET]->(a:IdentityAsset {id: $asset_id})
            DELETE r, a
            """
            neo4j_client.execute_query(query, {
                "user_id": current_user["user_id"],
                "asset_id": asset_id
            })
            logger.info(f"Asset unlinked for user {current_user['user_id']}: {asset_id}")
            return {"status": "success", "message": "Asset unlinked successfully"}
        except Exception as e:
            logger.error(f"Neo4j query failed: {e}")
    
    # Fallback to mock data
    logger.warning("Using mock data for asset unlinking")
    global MOCK_ASSETS
    MOCK_ASSETS = [a for a in MOCK_ASSETS if a["id"] != asset_id]
    return {"status": "success", "message": "Asset unlinked successfully"}
