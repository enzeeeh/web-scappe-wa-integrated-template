"""
CRUD Operations

Database operations for creating, reading, updating, and deleting data.
Provides an abstraction layer between the API and database models.
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, asc, func
from typing import List, Optional, Dict, Any, Union
from datetime import datetime, timedelta
import logging
import json

from database import GenericItem, UserFilter, MatchLog
from models import ItemCreate, UserFilterCreate, UserFilterUpdate, FilterCondition

logger = logging.getLogger(__name__)


class ItemCRUD:
    """CRUD operations for GenericItem"""
    
    @staticmethod
    def create_item(db: Session, item: ItemCreate) -> GenericItem:
        """Create a new item"""
        db_item = GenericItem(
            title=item.title,
            price=item.price,
            category=item.category,
            url=item.url,
            description=item.description,
            image_url=item.image_url,
            date_posted=item.date_posted,
            source_url=item.source_url,
            raw_data=item.raw_data or {}
        )
        
        if item.scraped_at:
            db_item.timestamp = item.scraped_at
            
        db.add(db_item)
        db.commit()
        db.refresh(db_item)
        return db_item
    
    @staticmethod
    def create_items_batch(db: Session, items: List[ItemCreate]) -> List[GenericItem]:
        """Create multiple items in a batch"""
        db_items = []
        
        for item in items:
            db_item = GenericItem(
                title=item.title,
                price=item.price,
                category=item.category,
                url=item.url,
                description=item.description,
                image_url=item.image_url,
                date_posted=item.date_posted,
                source_url=item.source_url,
                raw_data=item.raw_data or {}
            )
            
            if item.scraped_at:
                db_item.timestamp = item.scraped_at
                
            db_items.append(db_item)
        
        db.add_all(db_items)
        db.commit()
        
        for db_item in db_items:
            db.refresh(db_item)
            
        return db_items
    
    @staticmethod
    def get_item(db: Session, item_id: int) -> Optional[GenericItem]:
        """Get item by ID"""
        return db.query(GenericItem).filter(GenericItem.id == item_id).first()
    
    @staticmethod
    def get_items(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        category: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        search: Optional[str] = None,
        sort_by: str = "timestamp",
        sort_order: str = "desc"
    ) -> List[GenericItem]:
        """Get items with filtering and pagination"""
        query = db.query(GenericItem)
        
        # Apply filters
        if category:
            query = query.filter(GenericItem.category.ilike(f"%{category}%"))
        
        if min_price is not None:
            query = query.filter(GenericItem.price >= min_price)
            
        if max_price is not None:
            query = query.filter(GenericItem.price <= max_price)
            
        if search:
            search_filter = or_(
                GenericItem.title.ilike(f"%{search}%"),
                GenericItem.description.ilike(f"%{search}%")
            )
            query = query.filter(search_filter)
        
        # Apply sorting
        sort_column = getattr(GenericItem, sort_by, GenericItem.timestamp)
        if sort_order.lower() == "asc":
            query = query.order_by(asc(sort_column))
        else:
            query = query.order_by(desc(sort_column))
        
        return query.offset(skip).limit(limit).all()
    
    @staticmethod
    def get_items_count(
        db: Session,
        category: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        search: Optional[str] = None
    ) -> int:
        """Get total count of items matching filters"""
        query = db.query(GenericItem)
        
        if category:
            query = query.filter(GenericItem.category.ilike(f"%{category}%"))
        
        if min_price is not None:
            query = query.filter(GenericItem.price >= min_price)
            
        if max_price is not None:
            query = query.filter(GenericItem.price <= max_price)
            
        if search:
            search_filter = or_(
                GenericItem.title.ilike(f"%{search}%"),
                GenericItem.description.ilike(f"%{search}%")
            )
            query = query.filter(search_filter)
        
        return query.count()
    
    @staticmethod
    def delete_item(db: Session, item_id: int) -> bool:
        """Delete an item"""
        item = db.query(GenericItem).filter(GenericItem.id == item_id).first()
        if item:
            db.delete(item)
            db.commit()
            return True
        return False
    
    @staticmethod
    def get_recent_items(db: Session, hours: int = 24) -> List[GenericItem]:
        """Get items from the last N hours"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        return db.query(GenericItem).filter(
            GenericItem.timestamp >= cutoff_time
        ).order_by(desc(GenericItem.timestamp)).all()


class UserFilterCRUD:
    """CRUD operations for UserFilter"""
    
    @staticmethod
    def create_filter(db: Session, filter_data: UserFilterCreate) -> UserFilter:
        """Create a new user filter"""
        db_filter = UserFilter(
            name=filter_data.name,
            phone=filter_data.phone,
            filter_json=filter_data.filter_condition.dict(),
            is_active=filter_data.is_active
        )
        
        db.add(db_filter)
        db.commit()
        db.refresh(db_filter)
        return db_filter
    
    @staticmethod
    def get_filter(db: Session, filter_id: int) -> Optional[UserFilter]:
        """Get filter by ID"""
        return db.query(UserFilter).filter(UserFilter.id == filter_id).first()
    
    @staticmethod
    def get_filters(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        phone: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> List[UserFilter]:
        """Get filters with filtering and pagination"""
        query = db.query(UserFilter)
        
        if phone:
            query = query.filter(UserFilter.phone == phone)
            
        if is_active is not None:
            query = query.filter(UserFilter.is_active == is_active)
        
        return query.order_by(desc(UserFilter.created_at)).offset(skip).limit(limit).all()
    
    @staticmethod
    def update_filter(db: Session, filter_id: int, filter_update: UserFilterUpdate) -> Optional[UserFilter]:
        """Update a user filter"""
        db_filter = db.query(UserFilter).filter(UserFilter.id == filter_id).first()
        
        if not db_filter:
            return None
        
        update_data = filter_update.dict(exclude_unset=True)
        
        for field, value in update_data.items():
            if field == "filter_condition" and value is not None:
                setattr(db_filter, "filter_json", value.dict())
            else:
                setattr(db_filter, field, value)
        
        db_filter.updated_at = datetime.now()
        db.commit()
        db.refresh(db_filter)
        return db_filter
    
    @staticmethod
    def delete_filter(db: Session, filter_id: int) -> bool:
        """Delete a user filter"""
        db_filter = db.query(UserFilter).filter(UserFilter.id == filter_id).first()
        if db_filter:
            db.delete(db_filter)
            db.commit()
            return True
        return False
    
    @staticmethod
    def get_active_filters(db: Session) -> List[UserFilter]:
        """Get all active filters"""
        return db.query(UserFilter).filter(UserFilter.is_active == True).all()


class MatchLogCRUD:
    """CRUD operations for MatchLog"""
    
    @staticmethod
    def create_match(
        db: Session,
        filter_id: int,
        item_id: int,
        notification_status: str = "pending"
    ) -> MatchLog:
        """Create a new match log entry"""
        db_match = MatchLog(
            filter_id=filter_id,
            item_id=item_id,
            notification_status=notification_status
        )
        
        db.add(db_match)
        db.commit()
        db.refresh(db_match)
        return db_match
    
    @staticmethod
    def update_match_status(
        db: Session,
        match_id: int,
        status: str,
        notification_id: Optional[str] = None,
        error_message: Optional[str] = None
    ) -> Optional[MatchLog]:
        """Update match notification status"""
        db_match = db.query(MatchLog).filter(MatchLog.id == match_id).first()
        
        if db_match:
            db_match.notification_status = status
            if notification_id:
                db_match.notification_id = notification_id
            if error_message:
                db_match.error_message = error_message
            if status == "failed":
                db_match.retry_count += 1
            
            db.commit()
            db.refresh(db_match)
            
        return db_match
    
    @staticmethod
    def get_matches(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        filter_id: Optional[int] = None,
        status: Optional[str] = None
    ) -> List[MatchLog]:
        """Get matches with filtering"""
        query = db.query(MatchLog)
        
        if filter_id:
            query = query.filter(MatchLog.filter_id == filter_id)
            
        if status:
            query = query.filter(MatchLog.notification_status == status)
        
        return query.order_by(desc(MatchLog.sent_at)).offset(skip).limit(limit).all()
    
    @staticmethod
    def get_pending_matches(db: Session) -> List[MatchLog]:
        """Get all pending matches that need notification"""
        return db.query(MatchLog).filter(
            MatchLog.notification_status == "pending"
        ).order_by(MatchLog.sent_at).all()
    
    @staticmethod
    def check_duplicate_match(db: Session, filter_id: int, item_id: int) -> bool:
        """Check if a match already exists"""
        existing = db.query(MatchLog).filter(
            and_(
                MatchLog.filter_id == filter_id,
                MatchLog.item_id == item_id
            )
        ).first()
        
        return existing is not None


# Convenience functions
def get_item(db: Session, item_id: int):
    return ItemCRUD.get_item(db, item_id)

def get_items(db: Session, skip: int = 0, limit: int = 100, **filters):
    return ItemCRUD.get_items(db, skip, limit, **filters)

def create_item(db: Session, item: ItemCreate):
    return ItemCRUD.create_item(db, item)

def create_items_batch(db: Session, items: List[ItemCreate]):
    return ItemCRUD.create_items_batch(db, items)