"""
Pydantic models for Audit Trail entries
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime


class AuditEntry(BaseModel):
    id: Optional[str] = None
    node_id: Optional[str] = None
    action: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    actor_id: str
    actor_role: Optional[str] = None
    org_id: str
    reason: Optional[str] = None
    metadata: Dict[str, Any] = {}
    timestamp: Optional[datetime] = None


class PointInTimeQuery(BaseModel):
    """Query to reconstruct a node's state at a point in time"""
    node_id: str = Field(..., description="Node to query")
    target_timestamp: datetime = Field(..., description="Point in time to reconstruct")


class ComplianceExportRequest(BaseModel):
    """Request for anonymized compliance export"""
    start_date: datetime = Field(..., description="Start of date range")
    end_date: datetime = Field(..., description="End of date range")
    node_id: Optional[str] = Field(None, description="Filter by specific node")
    actions: Optional[list] = Field(None, description="Filter by action types")
