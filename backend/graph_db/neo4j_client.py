"""
SetuRaksha — Neo4j Graph Database Client
=========================================
Handles all Neo4j operations: connection management, schema creation,
data ingestion, querying, and risk propagation updates.

Uses the Bolt protocol for efficient binary communication with Neo4j.
"""

import os
import json
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from dataclasses import asdict

from neo4j import GraphDatabase, Session, Record
from neo4j.exceptions import ServiceUnavailable, AuthError

from schema.graph_schema import (
    NodeType, EdgeType, NODE_SCHEMAS, EDGE_SCHEMAS,
    RiskLevel, get_risk_level, RISK_COLORS
)


class Neo4jClient:
    """Client for interacting with Neo4j graph database for SetuRaksha."""

    def __init__(
        self,
        uri: str = None,
        user: str = None,
        password: str = None,
        database: str = "seturaksha",
    ):
        self.uri = uri or os.getenv("NEO4J_URI", "bolt://localhost:7687")
        self.user = user or os.getenv("NEO4J_USER", "neo4j")
        self.password = password or os.getenv("NEO4J_PASSWORD", "seturaksha123")
        self.database = database
        self._driver = None

    def connect(self) -> bool:
        """Establish connection to Neo4j database."""
        try:
            self._driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password),
                max_connection_pool_size=50,
                connection_timeout=10,
            )
            # Verify connectivity
            with self._driver.session(database=self.database) as session:
                result = session.run("RETURN 1 AS test")
                record = result.single()
                if record and record["test"] == 1:
                    print(f"✅ Connected to Neo4j at {self.uri}")
                    return True
            return False
        except (ServiceUnavailable, AuthError) as e:
            print(f"❌ Failed to connect to Neo4j: {e}")
            return False

    def disconnect(self):
        """Close the connection pool."""
        if self._driver:
            self._driver.close()
            print("Disconnected from Neo4j")

    @property
    def session(self) -> Session:
        """Get a new session from the connection pool."""
        if not self._driver:
            raise RuntimeError("Not connected to Neo4j. Call connect() first.")
        return self._driver.session(database=self.database)

    # ─── Schema Management ────────────────────────────────────────────

    def create_constraints(self):
        """Create uniqueness constraints and indexes for each node type."""
        constraints = [
            # Person constraints
            "CREATE CONSTRAINT person_id_unique IF NOT EXISTS FOR (p:Person) REQUIRE p.person_id IS UNIQUE",
            "CREATE INDEX person_name_index IF NOT EXISTS FOR (p:Person) ON (p.name)",
            "CREATE INDEX person_risk_index IF NOT EXISTS FOR (p:Person) ON (p.risk_level)",
            
            # Identity document constraints
            "CREATE CONSTRAINT aadhaar_id_unique IF NOT EXISTS FOR (a:Aadhaar) REQUIRE a.aadhaar_id IS UNIQUE",
            "CREATE CONSTRAINT sim_id_unique IF NOT EXISTS FOR (s:SIM) REQUIRE s.sim_id IS UNIQUE",
            "CREATE CONSTRAINT account_id_unique IF NOT EXISTS FOR (b:BankAccount) REQUIRE b.account_id IS UNIQUE",
            "CREATE CONSTRAINT upi_id_unique IF NOT EXISTS FOR (u:UPIMap) REQUIRE u.upi_id IS UNIQUE",
            "CREATE CONSTRAINT email_id_unique IF NOT EXISTS FOR (e:Email) REQUIRE e.email_id IS UNIQUE",
            "CREATE CONSTRAINT pan_id_unique IF NOT EXISTS FOR (p:PAN) REQUIRE p.pan_id IS UNIQUE",
            "CREATE CONSTRAINT passport_id_unique IF NOT EXISTS FOR (p:Passport) REQUIRE p.passport_id IS UNIQUE",
            "CREATE CONSTRAINT device_id_unique IF NOT EXISTS FOR (d:Device) REQUIRE d.device_id IS UNIQUE",
            "CREATE CONSTRAINT txn_id_unique IF NOT EXISTS FOR (t:Transaction) REQUIRE t.txn_id IS UNIQUE",
            "CREATE CONSTRAINT location_id_unique IF NOT EXISTS FOR (l:Location) REQUIRE l.location_id IS UNIQUE",
            
            # Risk level indexes for fast queries
            "CREATE INDEX risk_level_index IF NOT EXISTS FOR (n) ON (n.risk_level)",
        ]

        with self.session as session:
            for constraint in constraints:
                try:
                    session.run(constraint)
                except Exception as e:
                    print(f"  ⚠️  Constraint/index warning: {e}")

        print("✅ Database constraints and indexes created")

    def clear_database(self):
        """Clear all nodes and relationships (for fresh ingestion)."""
        with self.session as session:
            session.run("MATCH (n) DETACH DELETE n")
        print("🗑️  Database cleared")

    # ─── Data Ingestion ───────────────────────────────────────────────

    def _sanitize_properties(self, props: Dict) -> Dict:
        """Clean and prepare properties for Neo4j ingestion."""
        sanitized = {}
        for k, v in props.items():
            if v is None:
                continue
            if isinstance(v, bool):
                sanitized[k] = v
            elif isinstance(v, (int, float)):
                sanitized[k] = v
            elif isinstance(v, str):
                sanitized[k] = v
            elif isinstance(v, datetime):
                sanitized[k] = v.isoformat()
            elif isinstance(v, list):
                sanitized[k] = json.dumps(v)
            else:
                sanitized[k] = str(v)
        return sanitized

    def create_node(self, node_type: str, properties: Dict) -> str:
        """
        Create a single node in Neo4j.
        
        Args:
            node_type: The node label (e.g., "Person", "Aadhaar")
            properties: Node properties dict
            
        Returns:
            The ID of the created node
        """
        props = self._sanitize_properties(properties)
        node_id = properties.get(f"{node_type.lower()}_id") or properties.get(f"{node_type.lower()}_id") or properties.get("person_id")
        
        # Remove internal/private fields
        props.pop("is_simulated", None)
        props.pop("__dataclass_fields__", None)
        
        query = f"""
        MERGE (n:{node_type} {{{self._id_field(node_type)}: $node_id}})
        SET n += $props
        RETURN n
        """
        
        with self.session as session:
            session.run(query, node_id=node_id, props=props)

        return node_id

    def _id_field(self, node_type: str) -> str:
        """Map node type to its ID field name."""
        mapping = {
            "Person": "person_id",
            "Aadhaar": "aadhaar_id",
            "SIM": "sim_id",
            "BankAccount": "account_id",
            "UPIMap": "upi_id",
            "Email": "email_id",
            "PAN": "pan_id",
            "Device": "device_id",
            "Transaction": "txn_id",
            "Location": "location_id",
            "Passport": "passport_id",
            "AttackEvent": "event_id",
        }
        return mapping.get(node_type, f"{node_type.lower()}_id")

    def create_relationship(
        self,
        source_id: str,
        target_id: str,
        rel_type: str,
        properties: Optional[Dict] = None,
        source_label: str = None,
        target_label: str = None,
    ):
        """
        Create a relationship between two nodes.
        
        Tries all node labels to find the source/target nodes.
        """
        source_field = "person_id"  # default
        target_field = "person_id"
        
        # Try to find correct ID field based on ID prefix
        if source_id:
            if source_id.startswith("AADHAAR"):
                source_field = "aadhaar_id"
            elif source_id.startswith("SIM"):
                source_field = "sim_id"
            elif source_id.startswith("ACC") or source_id.startswith("BANK"):
                source_field = "account_id"
            elif source_id.startswith("UPI"):
                source_field = "upi_id"
            elif source_id.startswith("EMAIL"):
                source_field = "email_id"
            elif source_id.startswith("PAN"):
                source_field = "pan_id"
            elif source_id.startswith("DEV"):
                source_field = "device_id"
            elif source_id.startswith("TXN"):
                source_field = "txn_id"
            elif source_id.startswith("LOC"):
                source_field = "location_id"
            elif source_id.startswith("PP"):
                source_field = "passport_id"
            elif source_id.startswith("SCEN") or source_id.startswith("EVENT"):
                source_field = "event_id"

        if target_id:
            if target_id.startswith("AADHAAR"):
                target_field = "aadhaar_id"
            elif target_id.startswith("SIM"):
                target_field = "sim_id"
            elif target_id.startswith("ACC") or target_id.startswith("BANK"):
                target_field = "account_id"
            elif target_id.startswith("UPI"):
                target_field = "upi_id"
            elif target_id.startswith("EMAIL"):
                target_field = "email_id"
            elif target_id.startswith("PAN"):
                target_field = "pan_id"
            elif target_id.startswith("DEV"):
                target_field = "device_id"
            elif target_id.startswith("TXN"):
                target_field = "txn_id"
            elif target_id.startswith("LOC"):
                target_field = "location_id"
            elif target_id.startswith("PP"):
                target_field = "passport_id"
            elif target_id.startswith("SCEN") or target_id.startswith("EVENT"):
                target_field = "event_id"

        props = self._sanitize_properties(properties or {})
        
        query = f"""
        MATCH (source {{{source_field}: $source_id}})
        MATCH (target {{{target_field}: $target_id}})
        MERGE (source)-[r:{rel_type}]->(target)
        SET r += $props
        RETURN r
        """
        
        with self.session as session:
            try:
                session.run(query, source_id=source_id, target_id=target_id, props=props)
            except Exception as e:
                print(f"  ⚠️  Relationship warning: {e} for {source_id} -[{rel_type}]-> {target_id}")

    def ingest_dataset(self, dataset: Dict, batch_size: int = 100):
        """
        Ingest a full dataset (nodes + edges) into Neo4j.
        
        Args:
            dataset: Dict with 'nodes' and 'edges' keys
            batch_size: Number of items per transaction batch
        """
        print("🚀 Starting dataset ingestion...")

        # Create constraints first
        self.create_constraints()

        # Map node types to their Neo4j labels
        type_mapping = {
            "person": "Person",
            "aadhaar": "Aadhaar",
            "sim": "SIM",
            "bank_account": "BankAccount",
            "upi": "UPIMap",
            "email": "Email",
            "pan": "PAN",
            "device": "Device",
            "transaction": "Transaction",
            "location": "Location",
            "passport": "Passport",
            "attack_event": "AttackEvent",
        }

        # Ingest nodes
        total_nodes = 0
        for node_key, nodes in dataset.get("nodes", {}).items():
            label = type_mapping.get(node_key)
            if not label:
                print(f"  ⚠️  Unknown node type: {node_key}, skipping")
                continue

            print(f"  Ingesting {len(nodes)} {label} nodes...")
            for i, node_data in enumerate(nodes):
                if isinstance(node_data, dict):
                    self.create_node(label, node_data)
                    total_nodes += 1
                if (i + 1) % batch_size == 0:
                    print(f"    ... {i+1}/{len(nodes)}")

        print(f"✅ {total_nodes} nodes ingested")

        # Ingest edges
        total_edges = 0
        edges = dataset.get("edges", [])
        print(f"  Ingesting {len(edges)} relationships...")
        for i, edge in enumerate(edges):
            self.create_relationship(
                source_id=edge["source"],
                target_id=edge["target"],
                rel_type=edge["type"],
                properties=edge.get("props", {}),
            )
            total_edges += 1
            if (i + 1) % batch_size == 0:
                print(f"    ... {i+1}/{len(edges)}")

        print(f"✅ {total_edges} relationships ingested")
        print("🎉 Dataset ingestion complete!")

    # ─── Query Methods ────────────────────────────────────────────────

    def get_person_identity_graph(self, person_id: str) -> Dict:
        """
        Get the complete identity graph for a person (ego network).
        
        Returns all nodes and relationships connected to this person.
        """
        query = """
        MATCH (p:Person {person_id: $person_id})
        OPTIONAL MATCH (p)-[r]->(connected)
        OPTIONAL MATCH (connected)-[r2]-(further)
        RETURN p AS person, 
               collect(DISTINCT {node: connected, rel: r}) AS direct_connections,
               collect(DISTINCT {node: further, rel: r2}) AS indirect_connections
        """
        
        with self.session as session:
            result = session.run(query, person_id=person_id)
            record = result.single()
            
            if not record:
                return {"error": f"Person {person_id} not found"}
            
            person = dict(record["person"])
            connections = []
            
            for conn in record["direct_connections"]:
                if conn["node"]:
                    connections.append({
                        "node": dict(conn["node"]),
                        "relationship": dict(conn["rel"]) if conn["rel"] else None,
                    })
            
            return {
                "person": person,
                "connections": connections,
                "total_connections": len(connections),
            }

    def get_risk_alerts(self, min_risk: str = "MEDIUM", limit: int = 20) -> List[Dict]:
        """
        Get all nodes with risk level above threshold.
        
        Args:
            min_risk: Minimum risk level filter
            limit: Maximum number of alerts to return
        """
        query = """
        MATCH (n)
        WHERE n.risk_level IN $risk_levels
        OPTIONAL MATCH (n)<-[r:COMPROMISED_BY]-(e:AttackEvent)
        RETURN n, 
               labels(n) AS node_type,
               e.event_id AS event_id,
               e.attack_type AS attack_type
        ORDER BY 
            CASE n.risk_level 
                WHEN 'CRITICAL' THEN 0
                WHEN 'HIGH' THEN 1
                WHEN 'MEDIUM' THEN 2
                ELSE 3
            END
        LIMIT $limit
        """
        
        risk_order = {"SAFE": [], "LOW": ["LOW"], "MEDIUM": ["MEDIUM", "HIGH", "CRITICAL"],
                      "HIGH": ["HIGH", "CRITICAL"], "CRITICAL": ["CRITICAL"]}
        risk_levels = risk_order.get(min_risk, ["MEDIUM", "HIGH", "CRITICAL"])

        with self.session as session:
            result = session.run(query, risk_levels=risk_levels, limit=limit)
            alerts = []
            for record in result:
                node = dict(record["n"])
                node_type = record["node_type"]
                alerts.append({
                    "node_id": node.get("person_id") or node.get(f"{str(node_type[0]).lower()}_id"),
                    "node_type": node_type[0] if node_type else "Unknown",
                    "risk_level": node.get("risk_level", "UNKNOWN"),
                    "event_id": record.get("event_id"),
                    "attack_type": record.get("attack_type"),
                    "properties": node,
                })
            return alerts

    def get_attack_chain(self, event_id: str) -> Dict:
        """
        Trace the full attack chain for a given attack event.
        Follows COMPROMISED_BY relationships and propagations.
        """
        query = """
        MATCH (e:AttackEvent {event_id: $event_id})
        OPTIONAL MATCH (e)<-[r:COMPROMISED_BY]-(compromised)
        OPTIONAL MATCH (compromised)-[:LINKED_TO|HAS_*]-(related)
        RETURN e AS event,
               collect(DISTINCT compromised) AS compromised_nodes,
               collect(DISTINCT related) AS related_nodes
        """
        
        with self.session as session:
            result = session.run(query, event_id=event_id)
            record = result.single()
            
            if not record:
                return {"error": f"Event {event_id} not found"}
            
            return {
                "event": dict(record["event"]),
                "compromised_nodes": [dict(n) for n in record["compromised_nodes"] if n],
                "related_nodes": [dict(n) for n in record["related_nodes"] if n],
            }

    def get_all_identities_summary(self) -> Dict:
        """Get a summary of all identities in the graph."""
        query = """
        MATCH (n)
        WITH labels(n) AS node_labels, n.risk_level AS risk, count(*) AS count
        RETURN node_labels[0] AS node_type, risk, count
        ORDER BY node_type, risk
        """
        
        with self.session as session:
            result = session.run(query)
            summary = {}
            for record in result:
                ntype = record["node_type"] or "Unknown"
                risk = record["risk"] or "UNKNOWN"
                count = record["count"]
                if ntype not in summary:
                    summary[ntype] = {"total": 0, "by_risk": {}}
                summary[ntype]["total"] += count
                summary[ntype]["by_risk"][risk] = summary[ntype]["by_risk"].get(risk, 0) + count
            return summary

    def get_propagation_path(self, node_id: str, depth: int = 2) -> List[Dict]:
        """
        Get the risk propagation path from a compromised node.
        
        Args:
            node_id: Starting node ID
            depth: How many hops to traverse
            
        Returns:
            List of affected nodes with propagation scores
        """
        query = f"""
        MATCH (start {{person_id: $node_id}})-[*1..{depth}]-(affected)
        WHERE start <> affected
        RETURN DISTINCT affected, 
               length(shortestPath((start)-[*1..{depth}]-(affected))) AS hops
        ORDER BY hops
        """
        
        # Try different ID fields
        id_fields = ["person_id", "aadhaar_id", "sim_id", "account_id", 
                     "upi_id", "email_id", "pan_id", "device_id", "txn_id"]
        
        with self.session as session:
            for field in id_fields:
                query = f"""
                MATCH (start {{{field}: $node_id}})-[*1..{depth}]-(affected)
                WHERE start <> affected
                RETURN DISTINCT affected, 
                       length(shortestPath((start)-[*1..{depth}]-(affected))) AS hops,
                       labels(affected) AS node_type
                ORDER BY hops
                """
                result = session.run(query, node_id=node_id)
                records = list(result)
                if records:
                    path = []
                    for record in records:
                        path.append({
                            "node": dict(record["affected"]),
                            "node_type": record["node_type"][0] if record["node_type"] else "Unknown",
                            "hops": record["hops"],
                        })
                    return path
            return []

    def update_risk_level(self, node_id: str, new_risk_level: str):
        """Update the risk level for a node by its ID."""
        # Try all ID fields
        id_fields = ["person_id", "aadhaar_id", "sim_id", "account_id",
                     "upi_id", "email_id", "pan_id", "device_id", "txn_id",
                     "location_id", "passport_id"]
        
        with self.session as session:
            for field in id_fields:
                query = f"""
                MATCH (n {{{field}: $node_id}})
                SET n.risk_level = $risk_level
                RETURN n
                """
                result = session.run(query, node_id=node_id, risk_level=new_risk_level)
                if result.single():
                    return True
        return False

    def get_stats(self) -> Dict:
        """Get overall database statistics."""
        query = """
        MATCH (n)
        RETURN labels(n) AS node_type, count(*) AS count
        ORDER BY count DESC
        """
        
        query_edges = """
        MATCH ()-[r]->()
        RETURN type(r) AS rel_type, count(*) AS count
        ORDER BY count DESC
        """
        
        with self.session as session:
            nodes = {}
            for record in session.run(query):
                ntype = record["node_type"][0] if record["node_type"] else "Unknown"
                nodes[ntype] = record["count"]
            
            edges = {}
            for record in session.run(query_edges):
                edges[record["rel_type"]] = record["count"]
            
            return {
                "total_nodes": sum(nodes.values()),
                "total_edges": sum(edges.values()),
                "nodes_by_type": nodes,
                "edges_by_type": edges,
            }


# ─── Convenience Functions ────────────────────────────────────────────

def create_client() -> Neo4jClient:
    """Create and connect a Neo4j client using environment variables."""
    client = Neo4jClient()
    if client.connect():
        return client
    return None


def ingest_from_json(client: Neo4jClient, filepath: str = "synthetic_data.json"):
    """Load a JSON dataset and ingest it into Neo4j."""
    with open(filepath, "r") as f:
        data = json.load(f)
    client.ingest_dataset(data)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Neo4j Database Operations for SetuRaksha")
    parser.add_argument("--action", choices=["connect", "clear", "ingest", "stats", "alerts"],
                       default="connect", help="Action to perform")
    parser.add_argument("--file", type=str, default="synthetic_data.json",
                       help="JSON data file for ingestion")
    parser.add_argument("--host", type=str, default="bolt://localhost:7687",
                       help="Neo4j host URI")
    
    args = parser.parse_args()
    
    client = Neo4jClient(uri=args.host)
    if not client.connect():
        exit(1)
    
    if args.action == "clear":
        client.clear_database()
    elif args.action == "ingest":
        ingest_from_json(client, args.file)
    elif args.action == "stats":
        stats = client.get_stats()
        print(json.dumps(stats, indent=2))
    elif args.action == "alerts":
        alerts = client.get_risk_alerts()
        print(json.dumps(alerts, indent=2))
    
    client.disconnect()
