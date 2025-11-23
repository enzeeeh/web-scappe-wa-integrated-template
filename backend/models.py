"""
Pydantic Models

Data validation models for the API using Pydantic v2.
These models define the structure of data flowing through the system.
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from enum import Enum


class ItemBase(BaseModel):
    """Base model for scraped items"""
    title: Optional[str] = None
    price: Optional[float] = None
    category: Optional[str] = None
    url: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    date_posted: Optional[str] = None
    source_url: Optional[str] = None
    

class ItemCreate(ItemBase):
    """Model for creating new items"""
    raw_data: Optional[Dict[str, Any]] = Field(default_factory=dict)
    scraped_at: Optional[datetime] = None


class ItemResponse(ItemBase):
    """Model for item API responses"""
    id: int
    timestamp: datetime
    raw_data: Dict[str, Any]
    
    model_config = ConfigDict(from_attributes=True)


class FilterOperator(str, Enum):
    """Supported filter operators"""
    EQUALS = "equals"
    GREATER_THAN = "gt"
    LESS_THAN = "lt"
    GREATER_EQUAL = "gte"
    LESS_EQUAL = "lte"
    IN_LIST = "in"
    CONTAINS = "contains"
    REGEX = "regex"
    RANGE = "range"


class FilterRule(BaseModel):
    """Individual filter rule"""
    field: str = Field(description="Field name to filter on")
    operator: FilterOperator = Field(description="Filter operator")
    value: Union[str, int, float, List[Union[str, int, float]]] = Field(description="Filter value(s)")
    case_sensitive: bool = Field(default=False, description="Whether string comparisons are case sensitive")


class FilterCondition(BaseModel):
    """Filter condition with multiple rules"""
    rules: List[FilterRule] = Field(description="List of filter rules")
    logic: str = Field(default="AND", description="Logic operator: AND or OR")


class UserFilterBase(BaseModel):
    """Base model for user filters"""
    name: str = Field(description="Filter name")
    phone: str = Field(description="WhatsApp phone number")
    filter_condition: FilterCondition = Field(description="Filter conditions")
    is_active: bool = Field(default=True, description="Whether filter is active")


class UserFilterCreate(UserFilterBase):
    """Model for creating user filters"""
    pass


class UserFilterUpdate(BaseModel):
    """Model for updating user filters"""
    name: Optional[str] = None
    phone: Optional[str] = None
    filter_condition: Optional[FilterCondition] = None
    is_active: Optional[bool] = None


class UserFilterResponse(UserFilterBase):
    """Model for user filter API responses"""
    id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class MatchLogResponse(BaseModel):
    """Model for match log API responses"""
    id: int
    filter_id: int
    item_id: int
    sent_at: datetime
    notification_status: str
    
    model_config = ConfigDict(from_attributes=True)


class ScraperPushRequest(BaseModel):
    """Model for scraper push requests"""
    items: List[ItemCreate] = Field(description="List of scraped items")
    timestamp: datetime = Field(description="Scraping timestamp")
    source: str = Field(default="scraper", description="Source identifier")


class ScraperPushResponse(BaseModel):
    """Model for scraper push responses"""
    processed_count: int = Field(description="Number of items processed")
    skipped_count: int = Field(description="Number of items skipped")
    errors: List[str] = Field(default_factory=list, description="Processing errors")
    timestamp: datetime = Field(description="Processing timestamp")


class NotificationRequest(BaseModel):
    """Model for notification requests"""
    phone: str = Field(description="WhatsApp phone number")
    message: str = Field(description="Message content")
    item_id: Optional[int] = None
    filter_id: Optional[int] = None


class NotificationResponse(BaseModel):
    """Model for notification responses"""
    success: bool = Field(description="Whether notification was sent successfully")
    message_id: Optional[str] = None
    error: Optional[str] = None
    timestamp: datetime = Field(description="Notification timestamp")


class FilterTestRequest(BaseModel):
    """Model for testing filters against items"""
    filter_condition: FilterCondition
    items: Optional[List[ItemResponse]] = None
    item_ids: Optional[List[int]] = None


class FilterTestResponse(BaseModel):
    """Model for filter test results"""
    matched_items: List[ItemResponse]
    total_matches: int
    filter_condition: FilterCondition


class SystemStatusResponse(BaseModel):
    """Model for system status responses"""
    status: str
    database_connected: bool
    total_items: int
    total_filters: int
    total_matches: int
    uptime: str
    version: str


class ErrorResponse(BaseModel):
    """Standard error response model"""
    detail: str
    error_code: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)


# Pagination models
class PaginationMeta(BaseModel):
    """Pagination metadata"""
    page: int
    per_page: int
    total: int
    pages: int


class PaginatedResponse(BaseModel):
    """Generic paginated response"""
    items: List[Any]
    meta: PaginationMeta