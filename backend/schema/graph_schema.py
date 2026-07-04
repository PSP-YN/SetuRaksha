"""
SetuRaksha — Heterogeneous Graph Schema
=========================================
Models India's digital identity infrastructure as a heterogeneous graph
for cross-network risk propagation and anomaly detection.

Node Types:
  - Person        : An individual (the central identity)
  - Aadhaar       : Aadhaar ID (UIDAI)
  - SIM           : Mobile SIM card (Telecom Operator)
  - BankAccount   : Bank account (Bank/Fintech)
  - UPIMap        : UPI handle/ID (UPI Apps like GPay, PhonePe)
  - Email         : Email address (Email Provider)
  - PAN           : PAN card (Income Tax Dept)
  - Device        : Device used for authentication/login
  - Transaction   : Financial transaction
  - Location      : Geographic location of events
  - Passport      : Passport document

Edge Types (Relationships):
  - HAS_AADHAAR        : Person → Aadhaar
  - HAS_SIM            : Person → SIM
  - HAS_BANK_ACCOUNT   : Person → BankAccount
  - HAS_UPI            : Person → UPIMap, BankAccount → UPIMap
  - HAS_EMAIL          : Person → Email
  - HAS_PAN            : Person → PAN
  - HAS_PASSPORT       : Person → Passport
  - USES_DEVICE        : Person → Device
  - PERFORMS           : Person → Transaction
  - FROM_ACCOUNT       : Transaction → BankAccount
  - TO_ACCOUNT         : Transaction → BankAccount
  - OCCURRED_AT        : Transaction → Location
  - REGISTERED_ON      : SIM → TelecomProvider (as property)
  - LINKED_TO          : Aadhaar → BankAccount, PAN → Aadhaar (cross-links)
  - COMPROMISED_BY     : (any node) → AttackEvent (marker for ground truth)
"""

from enum import Enum
from typing import Dict, List, Optional, Any
from datetime import datetime


class NodeType(str, Enum):
    """All node types in the heterogeneous graph."""
    PERSON = "Person"
    AADHAAR = "Aadhaar"
    SIM = "SIM"
    BANK_ACCOUNT = "BankAccount"
    UPI_MAP = "UPIMap"
    EMAIL = "Email"
    PAN = "PAN"
    DEVICE = "Device"
    TRANSACTION = "Transaction"
    LOCATION = "Location"
    PASSPORT = "Passport"
    ATTACK_EVENT = "AttackEvent"


class EdgeType(str, Enum):
    """All edge/relationship types in the heterogeneous graph."""
    HAS_AADHAAR = "HAS_AADHAAR"
    HAS_SIM = "HAS_SIM"
    HAS_BANK_ACCOUNT = "HAS_BANK_ACCOUNT"
    HAS_UPI = "HAS_UPI"
    HAS_EMAIL = "HAS_EMAIL"
    HAS_PAN = "HAS_PAN"
    HAS_PASSPORT = "HAS_PASSPORT"
    USES_DEVICE = "USES_DEVICE"
    PERFORMS = "PERFORMS"
    FROM_ACCOUNT = "FROM_ACCOUNT"
    TO_ACCOUNT = "TO_ACCOUNT"
    OCCURRED_AT = "OCCURRED_AT"
    LINKED_TO = "LINKED_TO"
    REGISTERED_ON = "REGISTERED_ON"
    BELONGS_TO = "BELONGS_TO"
    COMPROMISED_BY = "COMPROMISED_BY"


# ─── Node Property Schemas ─────────────────────────────────────────────

NODE_SCHEMAS: Dict[NodeType, Dict[str, Any]] = {
    NodeType.PERSON: {
        "properties": {
            "person_id": {"type": "str", "index": True, "unique": True},
            "name": {"type": "str"},
            "age": {"type": "int"},
            "city": {"type": "str"},
            "state": {"type": "str"},
            "phone": {"type": "str"},
            "email": {"type": "str"},
            "identity_score": {"type": "float", "default": 85.0},
            "risk_level": {"type": "str", "default": "SAFE"},
            "created_at": {"type": "datetime"},
            "is_compromised": {"type": "bool", "default": False},
        },
        "description": "An individual whose digital identity is being monitored.",
    },
    NodeType.AADHAAR: {
        "properties": {
            "aadhaar_id": {"type": "str", "index": True, "unique": True},
            "masked_aadhaar": {"type": "str"},
            "biometric_lock": {"type": "bool", "default": True},
            "verified": {"type": "bool", "default": True},
            "last_ekyc": {"type": "datetime", "nullable": True},
            "authority": {"type": "str", "default": "UIDAI"},
            "risk_level": {"type": "str", "default": "SAFE"},
        },
        "description": "Aadhaar identity document issued by UIDAI.",
    },
    NodeType.SIM: {
        "properties": {
            "sim_id": {"type": "str", "index": True, "unique": True},
            "phone_number": {"type": "str"},
            "provider": {"type": "str"},  # e.g., "Telecom-V1", "Airtel"
            "is_esim": {"type": "bool", "default": False},
            "status": {"type": "str", "default": "Active"},  # Active, Suspended, Ported
            "ported_from": {"type": "str", "nullable": True},
            "ported_at": {"type": "datetime", "nullable": True},
            "risk_level": {"type": "str", "default": "SAFE"},
        },
        "description": "Mobile SIM card with telecom provider details.",
    },
    NodeType.BANK_ACCOUNT: {
        "properties": {
            "account_id": {"type": "str", "index": True, "unique": True},
            "masked_account": {"type": "str"},
            "bank_name": {"type": "str"},
            "branch": {"type": "str"},
            "account_type": {"type": "str", "default": "Savings"},
            "daily_limit": {"type": "float", "default": 100000.0},
            "balance": {"type": "float"},
            "status": {"type": "str", "default": "Active"},
            "risk_level": {"type": "str", "default": "SAFE"},
        },
        "description": "Bank account at a financial institution.",
    },
    NodeType.UPI_MAP: {
        "properties": {
            "upi_id": {"type": "str", "index": True, "unique": True},
            "handle": {"type": "str"},  # e.g., "srini@okhdfc"
            "app": {"type": "str"},  # e.g., "GPay", "PhonePe", "Paytm"
            "linked_phone": {"type": "str"},
            "is_primary": {"type": "bool", "default": True},
            "status": {"type": "str", "default": "Active"},
            "risk_level": {"type": "str", "default": "SAFE"},
        },
        "description": "UPI handle/ID for payments.",
    },
    NodeType.EMAIL: {
        "properties": {
            "email_id": {"type": "str", "index": True, "unique": True},
            "email_address": {"type": "str"},
            "provider": {"type": "str"},
            "mfa_enabled": {"type": "bool", "default": True},
            "pwned_count": {"type": "int", "default": 0},
            "risk_level": {"type": "str", "default": "SAFE"},
        },
        "description": "Email address used for identity verification.",
    },
    NodeType.PAN: {
        "properties": {
            "pan_id": {"type": "str", "index": True, "unique": True},
            "masked_pan": {"type": "str"},
            "full_name": {"type": "str"},
            "verified": {"type": "bool", "default": True},
            "linked_to_aadhaar": {"type": "bool", "default": True},
            "risk_level": {"type": "str", "default": "SAFE"},
        },
        "description": "Permanent Account Number (PAN) from Income Tax Dept.",
    },
    NodeType.DEVICE: {
        "properties": {
            "device_id": {"type": "str", "index": True, "unique": True},
            "device_type": {"type": "str"},  # "Mobile", "Desktop", "Tablet"
            "os": {"type": "str"},  # "Android 14", "iOS 18", "Windows 11"
            "is_known": {"type": "bool", "default": True},
            "last_ip": {"type": "str", "nullable": True},
            "risk_level": {"type": "str", "default": "SAFE"},
        },
        "description": "Device used for authentication and transactions.",
    },
    NodeType.TRANSACTION: {
        "properties": {
            "txn_id": {"type": "str", "index": True, "unique": True},
            "amount": {"type": "float"},
            "type": {"type": "str"},  # "UPI", "NEFT", "IMPS", "WITHDRAWAL"
            "timestamp": {"type": "datetime"},
            "status": {"type": "str", "default": "Completed"},  # Completed, Failed, Flagged
            "is_fraudulent": {"type": "bool", "default": False},
            "risk_level": {"type": "str", "default": "SAFE"},
        },
        "description": "Financial transaction between accounts.",
    },
    NodeType.LOCATION: {
        "properties": {
            "location_id": {"type": "str", "index": True, "unique": True},
            "city": {"type": "str"},
            "state": {"type": "str"},
            "latitude": {"type": "float"},
            "longitude": {"type": "float"},
            "risk_level": {"type": "str", "default": "SAFE"},
        },
        "description": "Geographic location where events occur.",
    },
    NodeType.PASSPORT: {
        "properties": {
            "passport_id": {"type": "str", "index": True, "unique": True},
            "masked_passport": {"type": "str"},
            "nationality": {"type": "str", "default": "Indian"},
            "verified": {"type": "bool", "default": False},
            "linked_to_aadhaar": {"type": "bool", "default": False},
            "risk_level": {"type": "str", "default": "LOW"},
        },
        "description": "Passport document for international identity.",
    },
    NodeType.ATTACK_EVENT: {
        "properties": {
            "event_id": {"type": "str", "index": True, "unique": True},
            "attack_type": {"type": "str"},  # "SIM_SWAP", "UPI_FRAUD", "CREDENTIAL_THEFT", "PHISHING"
            "severity": {"type": "str"},  # "LOW", "MEDIUM", "HIGH", "CRITICAL"
            "description": {"type": "str"},
            "detected_at": {"type": "datetime"},
            "is_simulated": {"type": "bool", "default": True},
            "attack_chain": {"type": "list", "default": []},  # Ordered list of steps
        },
        "description": "Markers for ground-truth attack events (simulated or real).",
    },
}


# ─── Edge Property Schemas ─────────────────────────────────────────────

EDGE_SCHEMAS: Dict[EdgeType, Dict[str, Any]] = {
    EdgeType.HAS_AADHAAR: {
        "source": NodeType.PERSON,
        "target": NodeType.AADHAAR,
        "properties": {"linked_since": {"type": "datetime"}, "verified": {"type": "bool", "default": True}},
        "description": "Person owns/has an Aadhaar ID.",
    },
    EdgeType.HAS_SIM: {
        "source": NodeType.PERSON,
        "target": NodeType.SIM,
        "properties": {"activated_at": {"type": "datetime"}, "is_primary": {"type": "bool", "default": True}},
        "description": "Person owns a mobile SIM connection.",
    },
    EdgeType.HAS_BANK_ACCOUNT: {
        "source": NodeType.PERSON,
        "target": NodeType.BANK_ACCOUNT,
        "properties": {"opened_at": {"type": "datetime"}, "is_primary": {"type": "bool", "default": False}},
        "description": "Person has a bank account.",
    },
    EdgeType.HAS_UPI: {
        "source": NodeType.PERSON,
        "target": NodeType.UPI_MAP,
        "properties": {"registered_at": {"type": "datetime"}},
        "description": "Person registered a UPI handle.",
    },
    EdgeType.HAS_EMAIL: {
        "source": NodeType.PERSON,
        "target": NodeType.EMAIL,
        "properties": {"linked_since": {"type": "datetime"}, "is_primary": {"type": "bool", "default": True}},
        "description": "Person has an email address.",
    },
    EdgeType.HAS_PAN: {
        "source": NodeType.PERSON,
        "target": NodeType.PAN,
        "properties": {"linked_since": {"type": "datetime"}},
        "description": "Person has a PAN card.",
    },
    EdgeType.HAS_PASSPORT: {
        "source": NodeType.PERSON,
        "target": NodeType.PASSPORT,
        "properties": {"linked_since": {"type": "datetime"}},
        "description": "Person has a passport.",
    },
    EdgeType.USES_DEVICE: {
        "source": NodeType.PERSON,
        "target": NodeType.DEVICE,
        "properties": {"first_seen": {"type": "datetime"}, "last_seen": {"type": "datetime"}, "usage_count": {"type": "int", "default": 0}},
        "description": "Person uses a device for authentication.",
    },
    EdgeType.PERFORMS: {
        "source": NodeType.PERSON,
        "target": NodeType.TRANSACTION,
        "properties": {"initiated_at": {"type": "datetime"}},
        "description": "Person initiated a transaction.",
    },
    EdgeType.FROM_ACCOUNT: {
        "source": NodeType.TRANSACTION,
        "target": NodeType.BANK_ACCOUNT,
        "properties": {},
        "description": "Transaction originated from this account.",
    },
    EdgeType.TO_ACCOUNT: {
        "source": NodeType.TRANSACTION,
        "target": NodeType.BANK_ACCOUNT,
        "properties": {},
        "description": "Transaction was sent to this account.",
    },
    EdgeType.OCCURRED_AT: {
        "source": NodeType.TRANSACTION,
        "target": NodeType.LOCATION,
        "properties": {},
        "description": "Transaction occurred at this location (via IP geo or merchant).",
    },
    EdgeType.LINKED_TO: {
        "source": None,  # Multiple source types
        "target": None,  # Multiple target types
        "properties": {"linked_at": {"type": "datetime"}},
        "description": "Cross-link between identity documents (e.g., Aadhaar→PAN, Aadhaar→Bank).",
    },
    EdgeType.COMPROMISED_BY: {
        "source": None,  # Any identity node
        "target": NodeType.ATTACK_EVENT,
        "properties": {"propagated_risk_score": {"type": "float", "default": 0.0}},
        "description": "An identity node was compromised in an attack event.",
    },
}


# ─── Risk Levels ───────────────────────────────────────────────────────

class RiskLevel(str, Enum):
    SAFE = "SAFE"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

RISK_THRESHOLDS = {
    RiskLevel.SAFE: (0.0, 20.0),
    RiskLevel.LOW: (20.0, 40.0),
    RiskLevel.MEDIUM: (40.0, 65.0),
    RiskLevel.HIGH: (65.0, 85.0),
    RiskLevel.CRITICAL: (85.0, 100.0),
}

RISK_COLORS = {
    RiskLevel.SAFE: "#22c55e",
    RiskLevel.LOW: "#10b981",
    RiskLevel.MEDIUM: "#f59e0b",
    RiskLevel.HIGH: "#f97316",
    RiskLevel.CRITICAL: "#ef4444",
}


def get_risk_level(score: float) -> RiskLevel:
    """Map a numeric risk score to a risk level."""
    for level, (low, high) in RISK_THRESHOLDS.items():
        if low <= score < high:
            return level
    return RiskLevel.CRITICAL if score >= 85.0 else RiskLevel.SAFE


# ─── Attack Chain Templates ────────────────────────────────────────────

ATTACK_CHAIN_TEMPLATES = {
    "SIM_SWAP_TO_UPI_FRAUD": {
        "name": "SIM Swap → UPI Fraud Chain",
        "description": "Attacker ports victim's SIM to new device → intercepts OTP → registers new UPI → drains bank account",
        "steps": [
            "Attacker initiates SIM swap through fraudulent KYC",
            "SIM is ported to attacker-controlled device",
            "Attacker intercepts SMS OTPs for banking/UPI",
            "Attacker registers new UPI handle on victim's bank account",
            "Attacker transfers funds to mule accounts",
        ],
        "severity": "CRITICAL",
        "affected_nodes": ["SIM", "UPI_MAP", "BANK_ACCOUNT"],
    },
    "CREDENTIAL_STUFFING_CHAIN": {
        "name": "Credential Stuffing Across Services",
        "description": "Stolen password from one service used to access multiple identity-linked services",
        "steps": [
            "Attacker obtains credentials from a data breach (e.g., email provider)",
            "Attacker tries same credentials on banking portal",
            "Attacker logs into UPI app using saved payment methods",
            "Attacker initiates unauthorized transactions",
        ],
        "severity": "HIGH",
        "affected_nodes": ["EMAIL", "BANK_ACCOUNT", "UPI_MAP"],
    },
    "AADHAAR_EKYC_SPOOFING": {
        "name": "Aadhaar eKYC Spoofing Chain",
        "description": "Compromised Aadhaar used to open new bank accounts and obtain SIMs",
        "steps": [
            "Attacker obtains Aadhaar number (via breach or leak)",
            "Attacker bypasses biometric lock (simulated failure)",
            "Attacker performs eKYC to open new bank account",
            "Attacker obtains new SIM using Aadhaar as ID proof",
            "New SIM and bank used for money laundering",
        ],
        "severity": "CRITICAL",
        "affected_nodes": ["AADHAAR", "BANK_ACCOUNT", "SIM"],
    },
    "PHISHING_TO_OTP_FORWARDING": {
        "name": "Phishing → OTP Forwarding Chain",
        "description": "Phishing campaign captures banking credentials and tricks victim into forwarding OTP",
        "steps": [
            "Victim receives phishing SMS impersonating bank",
            "Victim enters credentials on fake banking portal",
            "Attacker triggers UPI payment requiring OTP",
            "Victim is social-engineered to forward OTP to attacker",
            "Attacker completes fraudulent transaction",
        ],
        "severity": "HIGH",
        "affected_nodes": ["PERSON", "BANK_ACCOUNT", "DEVICE"],
    },
}

# ─── Helper Functions ──────────────────────────────────────────────────

VALID_EDGES: Dict[NodeType, List[NodeType]] = {
    NodeType.PERSON: [NodeType.AADHAAR, NodeType.SIM, NodeType.BANK_ACCOUNT,
                      NodeType.UPI_MAP, NodeType.EMAIL, NodeType.PAN,
                      NodeType.PASSPORT, NodeType.DEVICE, NodeType.TRANSACTION],
    NodeType.TRANSACTION: [NodeType.BANK_ACCOUNT, NodeType.BANK_ACCOUNT, NodeType.LOCATION],
    NodeType.AADHAAR: [NodeType.BANK_ACCOUNT, NodeType.PAN],
    NodeType.BANK_ACCOUNT: [NodeType.UPI_MAP],
}


def validate_edge(source_type: NodeType, target_type: NodeType) -> bool:
    """Check if an edge between two node types is valid per schema."""
    valid_targets = VALID_EDGES.get(source_type, [])
    return target_type in valid_targets


def get_node_schema(node_type: NodeType) -> Optional[Dict]:
    """Get the property schema for a node type."""
    return NODE_SCHEMAS.get(node_type)


def get_edge_schema(edge_type: EdgeType) -> Optional[Dict]:
    """Get the property schema for an edge type."""
    return EDGE_SCHEMAS.get(edge_type)
