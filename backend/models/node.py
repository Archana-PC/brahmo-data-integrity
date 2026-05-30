"""
Pydantic models for Knowledge Nodes
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class KnowledgeNode(BaseModel):
    id: str
    org_id: str
    type: str
    title: str
    content: str
    importance: float
    status: str = "ACTIVE"
    superseded_by: Optional[str] = None
    department: Optional[str] = None
    compliance_tags: List[str] = []
    valid_until: Optional[datetime] = None
    created_by: str
    created_at: Optional[datetime] = None


class SupersedeRequest(BaseModel):
    """Request to supersede a node with new content"""
    old_node_id: str = Field(..., description="ID of node being superseded")
    new_node_id: str = Field(..., description="ID for the new replacement node")
    new_title: str = Field(..., description="Title for new node")
    new_content: str = Field(..., description="Updated content for new node")
    new_type: Optional[str] = None
    new_importance: Optional[float] = None
    actor_id: str = Field(..., description="User performing the supersede")
    reason: Optional[str] = Field(None, description="Why the supersede is happening")


class LegalHoldRequest(BaseModel):
    """Request to place/release a legal hold"""
    node_ids: List[str] = Field(..., description="Node IDs to hold/release")
    actor_id: str = Field(..., description="Admin placing/releasing the hold")
    reason: str = Field(..., description="Legal justification for hold")


class StatusChangeRequest(BaseModel):
    """Request to change a node's status"""
    node_id: str
    new_status: str
    actor_id: str
    reason: Optional[str] = None


class UserInfo(BaseModel):
    id: str
    org_id: str
    name: str
    role: str
    department: str
