"""
Database Configuration and Models

SQLAlchemy database setup with model definitions for the scraping system.
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, Text, DateTime, JSON, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from sqlalchemy.sql import func
from typing import Generator
import logging

from settings import get_database_url

# Configure logging
logger = logging.getLogger(__name__)

# Database setup
DATABASE_URL = get_database_url()

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=300,
    pool_size=10,
    max_overflow=20
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


# Database Models
class GenericItem(Base):
    """
    Generic item model that can store any type of scraped data
    """
    __tablename__ = "generic_item"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(Text, nullable=True, index=True)
    price = Column(Float, nullable=True, index=True)
    category = Column(String(200), nullable=True, index=True)
    url = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    image_url = Column(Text, nullable=True)
    date_posted = Column(String(50), nullable=True)
    source_url = Column(Text, nullable=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    raw_data = Column(JSON, nullable=True)
    
    # Relationships
    matches = relationship("MatchLog", back_populates="item")
    
    def __repr__(self):
        return f"<GenericItem(id={self.id}, title='{self.title}', price={self.price})>"


class UserFilter(Base):
    """
    User-defined filters for matching items
    """
    __tablename__ = "user_filter"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    phone = Column(String(20), nullable=False, index=True)
    filter_json = Column(JSON, nullable=False)
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    matches = relationship("MatchLog", back_populates="filter")
    
    def __repr__(self):
        return f"<UserFilter(id={self.id}, name='{self.name}', phone='{self.phone}')>"


class MatchLog(Base):
    """
    Log of filter matches and notifications sent
    """
    __tablename__ = "match_log"
    
    id = Column(Integer, primary_key=True, index=True)
    filter_id = Column(Integer, ForeignKey("user_filter.id"), nullable=False, index=True)
    item_id = Column(Integer, ForeignKey("generic_item.id"), nullable=False, index=True)
    sent_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    notification_status = Column(String(50), default="pending", index=True)
    notification_id = Column(String(200), nullable=True)
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    
    # Relationships
    filter = relationship("UserFilter", back_populates="matches")
    item = relationship("GenericItem", back_populates="matches")
    
    def __repr__(self):
        return f"<MatchLog(id={self.id}, filter_id={self.filter_id}, item_id={self.item_id})>"


# Database dependency
def get_db() -> Generator[Session, None, None]:
    """
    Database dependency that provides a SQLAlchemy session
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """
    Create all database tables
    """
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Error creating database tables: {e}")
        raise


def drop_tables():
    """
    Drop all database tables (use with caution!)
    """
    try:
        Base.metadata.drop_all(bind=engine)
        logger.info("Database tables dropped successfully")
    except Exception as e:
        logger.error(f"Error dropping database tables: {e}")
        raise


def check_database_connection() -> bool:
    """
    Check if database connection is working
    """
    try:
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False


# Database utilities
class DatabaseManager:
    """
    Database management utilities
    """
    
    @staticmethod
    def init_db():
        """Initialize database with tables and initial data"""
        create_tables()
        
    @staticmethod
    def reset_db():
        """Reset database (drop and recreate tables)"""
        drop_tables()
        create_tables()
        
    @staticmethod
    def get_stats() -> dict:
        """Get database statistics"""
        db = SessionLocal()
        try:
            stats = {
                "total_items": db.query(GenericItem).count(),
                "total_filters": db.query(UserFilter).count(),
                "active_filters": db.query(UserFilter).filter(UserFilter.is_active == True).count(),
                "total_matches": db.query(MatchLog).count(),
                "successful_notifications": db.query(MatchLog).filter(
                    MatchLog.notification_status == "sent"
                ).count()
            }
            return stats
        finally:
            db.close()


if __name__ == "__main__":
    # Create tables when run directly
    print("Creating database tables...")
    create_tables()
    print("Tables created successfully!")