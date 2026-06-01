from datetime import datetime
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field, field_validator

class EventType(str, Enum):
    ENTRY="ENTRY"; EXIT="EXIT"; ZONE_ENTER="ZONE_ENTER"; ZONE_EXIT="ZONE_EXIT"; ZONE_DWELL="ZONE_DWELL"
    BILLING_QUEUE_JOIN="BILLING_QUEUE_JOIN"; BILLING_QUEUE_ABANDON="BILLING_QUEUE_ABANDON"; REENTRY="REENTRY"

class EventMeta(BaseModel):
    queue_depth: Optional[int] = None
    sku_zone: Optional[str] = None
    session_seq: Optional[int] = None

class StoreEvent(BaseModel):
    event_id: str = Field(min_length=8)
    store_id: str
    camera_id: str
    visitor_id: str
    event_type: EventType
    timestamp: datetime
    zone_id: Optional[str] = None
    dwell_ms: int = Field(ge=0)
    is_staff: bool = False
    confidence: float = Field(ge=0, le=1)
    metadata: EventMeta = Field(default_factory=EventMeta)

    @field_validator("timestamp", mode="before")
    @classmethod
    def parse_ts(cls, v: Any):
        if isinstance(v, str) and v.endswith("Z"):
            return v.replace("Z", "+00:00")
        return v

class IngestRequest(BaseModel):
    events: list[StoreEvent] = Field(max_length=500)
