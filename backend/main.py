"""
FastAPI Main Application

Main entry point for the backend API server.
Handles all HTTP endpoints for the web scraping system.
"""

from fastapi import FastAPI, HTTPException, Depends, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging
import asyncio

# Local imports
from settings import get_settings
from database import get_db, create_tables, check_database_connection, DatabaseManager
from models import (
    ItemResponse, ItemCreate, UserFilterCreate, UserFilterUpdate, UserFilterResponse,
    ScraperPushRequest, ScraperPushResponse, FilterTestRequest, FilterTestResponse,
    NotificationRequest, NotificationResponse, SystemStatusResponse, ErrorResponse,
    PaginationMeta, PaginatedResponse, MatchLogResponse
)
from crud import ItemCRUD, UserFilterCRUD, MatchLogCRUD
from filters_engine import get_filter_engine, FilterValidator
from notifier import get_notifier, get_notification_queue

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Get settings
settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title=settings.api_title,
    description=settings.api_description,
    version=settings.api_version,
    debug=settings.debug
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=settings.allow_credentials,
    allow_methods=settings.allowed_methods,
    allow_headers=settings.allowed_headers,
)


# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    """Initialize the application"""
    logger.info("Starting Generic Scraper API...")
    
    # Create database tables
    try:
        create_tables()
        logger.info("Database tables initialized")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
    
    # Test database connection
    if check_database_connection():
        logger.info("Database connection successful")
    else:
        logger.error("Database connection failed")
    
    logger.info("API startup complete")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down Generic Scraper API...")


# Root endpoint
@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "message": "Generic Web Scraper API",
        "version": settings.api_version,
        "status": "running",
        "timestamp": datetime.now().isoformat()
    }


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    db_healthy = check_database_connection()
    
    return {
        "status": "healthy" if db_healthy else "unhealthy",
        "database": "connected" if db_healthy else "disconnected",
        "timestamp": datetime.now().isoformat()
    }


# System status endpoint
@app.get("/status", response_model=SystemStatusResponse)
async def get_system_status(db: Session = Depends(get_db)):
    """Get comprehensive system status"""
    db_stats = DatabaseManager.get_stats()
    
    return SystemStatusResponse(
        status="running",
        database_connected=check_database_connection(),
        total_items=db_stats["total_items"],
        total_filters=db_stats["total_filters"],
        total_matches=db_stats["total_matches"],
        uptime="N/A",  # Could implement uptime tracking
        version=settings.api_version
    )


# ============================================================================
# SCRAPER ENDPOINTS
# ============================================================================

@app.post("/scraper/push", response_model=ScraperPushResponse)
async def receive_scraped_data(
    request: ScraperPushRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Endpoint for scrapers to push new data
    """
    logger.info(f"Received {len(request.items)} items from scraper")
    
    try:
        # Create items in batch
        created_items = ItemCRUD.create_items_batch(db, request.items)
        
        # Process items against filters in background
        background_tasks.add_task(process_items_against_filters, created_items)
        
        return ScraperPushResponse(
            processed_count=len(created_items),
            skipped_count=0,
            errors=[],
            timestamp=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"Error processing scraped data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# ITEM ENDPOINTS
# ============================================================================

@app.get("/items", response_model=Dict[str, Any])
async def get_items(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    category: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    search: Optional[str] = None,
    sort_by: str = Query("timestamp", regex="^(timestamp|price|title|category)$"),
    sort_order: str = Query("desc", regex="^(asc|desc)$"),
    db: Session = Depends(get_db)
):
    """Get items with filtering and pagination"""
    
    # Get items
    items = ItemCRUD.get_items(
        db=db,
        skip=skip,
        limit=limit,
        category=category,
        min_price=min_price,
        max_price=max_price,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order
    )
    
    # Get total count
    total = ItemCRUD.get_items_count(
        db=db,
        category=category,
        min_price=min_price,
        max_price=max_price,
        search=search
    )
    
    # Calculate pagination
    pages = (total + limit - 1) // limit
    
    return {
        "items": [ItemResponse.model_validate(item) for item in items],
        "meta": PaginationMeta(
            page=(skip // limit) + 1,
            per_page=limit,
            total=total,
            pages=pages
        )
    }


@app.get("/items/{item_id}", response_model=ItemResponse)
async def get_item(item_id: int, db: Session = Depends(get_db)):
    """Get a specific item by ID"""
    item = ItemCRUD.get_item(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    return ItemResponse.model_validate(item)


@app.delete("/items/{item_id}")
async def delete_item(item_id: int, db: Session = Depends(get_db)):
    """Delete an item"""
    success = ItemCRUD.delete_item(db, item_id)
    if not success:
        raise HTTPException(status_code=404, detail="Item not found")
    
    return {"message": "Item deleted successfully"}


# ============================================================================
# FILTER ENDPOINTS
# ============================================================================

@app.post("/filters", response_model=UserFilterResponse)
async def create_filter(
    filter_data: UserFilterCreate,
    db: Session = Depends(get_db)
):
    """Create a new user filter"""
    
    # Validate filter condition
    errors = FilterValidator.validate_filter_condition(filter_data.filter_condition)
    if errors:
        raise HTTPException(status_code=400, detail=f"Filter validation errors: {', '.join(errors)}")
    
    try:
        created_filter = UserFilterCRUD.create_filter(db, filter_data)
        return UserFilterResponse.model_validate(created_filter)
    except Exception as e:
        logger.error(f"Error creating filter: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/filters", response_model=List[UserFilterResponse])
async def get_filters(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    phone: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    """Get user filters with filtering"""
    filters = UserFilterCRUD.get_filters(
        db=db,
        skip=skip,
        limit=limit,
        phone=phone,
        is_active=is_active
    )
    
    return [UserFilterResponse.model_validate(f) for f in filters]


@app.get("/filters/{filter_id}", response_model=UserFilterResponse)
async def get_filter(filter_id: int, db: Session = Depends(get_db)):
    """Get a specific filter by ID"""
    filter_obj = UserFilterCRUD.get_filter(db, filter_id)
    if not filter_obj:
        raise HTTPException(status_code=404, detail="Filter not found")
    
    return UserFilterResponse.model_validate(filter_obj)


@app.put("/filters/{filter_id}", response_model=UserFilterResponse)
async def update_filter(
    filter_id: int,
    filter_update: UserFilterUpdate,
    db: Session = Depends(get_db)
):
    """Update a user filter"""
    
    # Validate filter condition if provided
    if filter_update.filter_condition:
        errors = FilterValidator.validate_filter_condition(filter_update.filter_condition)
        if errors:
            raise HTTPException(status_code=400, detail=f"Filter validation errors: {', '.join(errors)}")
    
    updated_filter = UserFilterCRUD.update_filter(db, filter_id, filter_update)
    if not updated_filter:
        raise HTTPException(status_code=404, detail="Filter not found")
    
    return UserFilterResponse.model_validate(updated_filter)


@app.delete("/filters/{filter_id}")
async def delete_filter(filter_id: int, db: Session = Depends(get_db)):
    """Delete a user filter"""
    success = UserFilterCRUD.delete_filter(db, filter_id)
    if not success:
        raise HTTPException(status_code=404, detail="Filter not found")
    
    return {"message": "Filter deleted successfully"}


@app.post("/filters/test", response_model=FilterTestResponse)
async def test_filter(
    test_request: FilterTestRequest,
    db: Session = Depends(get_db)
):
    """Test a filter against items"""
    
    # Validate filter condition
    errors = FilterValidator.validate_filter_condition(test_request.filter_condition)
    if errors:
        raise HTTPException(status_code=400, detail=f"Filter validation errors: {', '.join(errors)}")
    
    filter_engine = get_filter_engine()
    
    # Get items to test against
    if test_request.item_ids:
        # Test against specific items
        items = []
        for item_id in test_request.item_ids:
            item = ItemCRUD.get_item(db, item_id)
            if item:
                items.append(item)
    else:
        # Test against recent items
        items = filter_engine.find_matching_items(db, test_request.filter_condition, limit=50)
    
    return FilterTestResponse(
        matched_items=[ItemResponse.model_validate(item) for item in items],
        total_matches=len(items),
        filter_condition=test_request.filter_condition
    )


# ============================================================================
# NOTIFICATION ENDPOINTS
# ============================================================================

@app.post("/notifications/send", response_model=NotificationResponse)
async def send_notification(
    notification: NotificationRequest,
    background_tasks: BackgroundTasks
):
    """Send a WhatsApp notification"""
    notifier = get_notifier()
    
    # Add to notification queue
    queue = get_notification_queue()
    await queue.add_custom_notification(notification.phone, notification.message)
    
    return NotificationResponse(
        success=True,
        message_id=None,  # Will be set when actually sent
        timestamp=datetime.now()
    )


@app.get("/notifications/status")
async def get_notification_status():
    """Get notification system status"""
    notifier = get_notifier()
    status = notifier.test_connection()
    
    return status


# ============================================================================
# MATCH LOG ENDPOINTS
# ============================================================================

@app.get("/matches", response_model=List[MatchLogResponse])
async def get_matches(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    filter_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get match logs"""
    matches = MatchLogCRUD.get_matches(
        db=db,
        skip=skip,
        limit=limit,
        filter_id=filter_id,
        status=status
    )
    
    return [MatchLogResponse.model_validate(match) for match in matches]


# ============================================================================
# BACKGROUND TASKS
# ============================================================================

async def process_items_against_filters(items: List[Any]):
    """Background task to process new items against all filters"""
    try:
        # Use a new database session for background task
        from database import SessionLocal
        db = SessionLocal()
        
        try:
            filter_engine = get_filter_engine()
            result = filter_engine.process_new_items(db, items)
            
            logger.info(f"Filter processing complete: {result}")
            
            # Send notifications for new matches
            await send_match_notifications(db)
            
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"Error in background filter processing: {e}")


async def send_match_notifications(db: Session):
    """Send notifications for pending matches"""
    try:
        pending_matches = MatchLogCRUD.get_pending_matches(db)
        
        if not pending_matches:
            return
        
        logger.info(f"Sending notifications for {len(pending_matches)} matches")
        
        queue = get_notification_queue()
        
        for match in pending_matches:
            try:
                # Get filter and item details
                filter_obj = UserFilterCRUD.get_filter(db, match.filter_id)
                item = ItemCRUD.get_item(db, match.item_id)
                
                if filter_obj and item:
                    # Add notification to queue
                    await queue.add_notification(
                        phone=filter_obj.phone,
                        item=item,
                        filter_name=filter_obj.name
                    )
                    
                    # Update match status
                    MatchLogCRUD.update_match_status(db, match.id, "queued")
                
            except Exception as e:
                logger.error(f"Error processing match {match.id}: {e}")
                MatchLogCRUD.update_match_status(db, match.id, "failed", error_message=str(e))
                
    except Exception as e:
        logger.error(f"Error in send_match_notifications: {e}")


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            detail=exc.detail,
            error_code=str(exc.status_code)
        ).dict()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            detail="Internal server error",
            error_code="500"
        ).dict()
    )


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.backend_host,
        port=settings.backend_port,
        reload=settings.debug,
        log_level="info"
    )