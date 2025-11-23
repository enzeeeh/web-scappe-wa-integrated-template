"""
WhatsApp Notification Service

Handles sending WhatsApp messages via Twilio API.
Provides formatted notification messages for matched items.
"""

import logging
from typing import Optional, Dict, Any
from datetime import datetime
import asyncio
from twilio.rest import Client
from twilio.base.exceptions import TwilioException
import json

from settings import get_settings
from database import GenericItem
from models import NotificationResponse

logger = logging.getLogger(__name__)


class WhatsAppNotifier:
    """
    WhatsApp notification service using Twilio
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.client = None
        self._init_client()
    
    def _init_client(self):
        """Initialize Twilio client"""
        try:
            if self.settings.twilio_account_sid and self.settings.twilio_auth_token:
                self.client = Client(
                    self.settings.twilio_account_sid,
                    self.settings.twilio_auth_token
                )
                logger.info("Twilio client initialized successfully")
            else:
                logger.warning("Twilio credentials not configured - notifications will be disabled")
        except Exception as e:
            logger.error(f"Failed to initialize Twilio client: {e}")
            self.client = None
    
    async def send_item_notification(
        self,
        phone: str,
        item: GenericItem,
        filter_name: Optional[str] = None
    ) -> NotificationResponse:
        """
        Send a WhatsApp notification about a matched item
        
        Args:
            phone: WhatsApp phone number (with country code)
            item: The matched item
            filter_name: Name of the filter that matched
            
        Returns:
            NotificationResponse with status and details
        """
        if not self.client:
            return NotificationResponse(
                success=False,
                error="WhatsApp notifications not configured",
                timestamp=datetime.now()
            )
        
        try:
            # Format the message
            message = self._format_item_message(item, filter_name)
            
            # Format phone number
            to_number = self._format_phone_number(phone)
            
            # Send message
            message_obj = self.client.messages.create(
                from_=self.settings.twilio_whatsapp_from,
                to=to_number,
                body=message
            )
            
            logger.info(f"WhatsApp message sent successfully: {message_obj.sid}")
            
            return NotificationResponse(
                success=True,
                message_id=message_obj.sid,
                timestamp=datetime.now()
            )
            
        except TwilioException as e:
            logger.error(f"Twilio error sending message to {phone}: {e}")
            return NotificationResponse(
                success=False,
                error=f"Twilio error: {str(e)}",
                timestamp=datetime.now()
            )
        except Exception as e:
            logger.error(f"Unexpected error sending message to {phone}: {e}")
            return NotificationResponse(
                success=False,
                error=f"Unexpected error: {str(e)}",
                timestamp=datetime.now()
            )
    
    async def send_custom_message(self, phone: str, message: str) -> NotificationResponse:
        """
        Send a custom WhatsApp message
        
        Args:
            phone: WhatsApp phone number
            message: Message content
            
        Returns:
            NotificationResponse with status and details
        """
        if not self.client:
            return NotificationResponse(
                success=False,
                error="WhatsApp notifications not configured",
                timestamp=datetime.now()
            )
        
        try:
            # Format phone number
            to_number = self._format_phone_number(phone)
            
            # Send message
            message_obj = self.client.messages.create(
                from_=self.settings.twilio_whatsapp_from,
                to=to_number,
                body=message
            )
            
            logger.info(f"Custom WhatsApp message sent: {message_obj.sid}")
            
            return NotificationResponse(
                success=True,
                message_id=message_obj.sid,
                timestamp=datetime.now()
            )
            
        except TwilioException as e:
            logger.error(f"Twilio error sending custom message: {e}")
            return NotificationResponse(
                success=False,
                error=f"Twilio error: {str(e)}",
                timestamp=datetime.now()
            )
        except Exception as e:
            logger.error(f"Unexpected error sending custom message: {e}")
            return NotificationResponse(
                success=False,
                error=f"Unexpected error: {str(e)}",
                timestamp=datetime.now()
            )
    
    def _format_item_message(self, item: GenericItem, filter_name: Optional[str] = None) -> str:
        """
        Format a notification message for an item
        
        Args:
            item: The item to format
            filter_name: Name of the matching filter
            
        Returns:
            Formatted message string
        """
        # Base message components
        parts = []
        
        if filter_name:
            parts.append(f"🔔 *{filter_name}* Alert")
        else:
            parts.append("🔔 *New Item Alert*")
        
        # Add title
        if item.title:
            parts.append(f"📝 *Title:* {item.title[:100]}")
        
        # Add price
        if item.price is not None:
            parts.append(f"💰 *Price:* ${item.price:,.2f}")
        
        # Add category
        if item.category:
            parts.append(f"🏷️ *Category:* {item.category}")
        
        # Add description (truncated)
        if item.description:
            desc = item.description[:200]
            if len(item.description) > 200:
                desc += "..."
            parts.append(f"📄 *Description:* {desc}")
        
        # Add URL
        if item.url:
            parts.append(f"🔗 *Link:* {item.url}")
        
        # Add timestamp
        parts.append(f"⏰ *Found:* {item.timestamp.strftime('%Y-%m-%d %H:%M')}")
        
        return "\n\n".join(parts)
    
    def _format_phone_number(self, phone: str) -> str:
        """
        Format phone number for WhatsApp
        
        Args:
            phone: Phone number string
            
        Returns:
            Formatted WhatsApp phone number
        """
        # Remove any non-digit characters except +
        cleaned = ''.join(c for c in phone if c.isdigit() or c == '+')
        
        # Add + if not present
        if not cleaned.startswith('+'):
            cleaned = '+' + cleaned
        
        # Format for WhatsApp
        return f"whatsapp:{cleaned}"
    
    def test_connection(self) -> Dict[str, Any]:
        """
        Test the Twilio connection and return status
        
        Returns:
            Dictionary with connection status
        """
        if not self.client:
            return {
                "status": "error",
                "message": "Twilio client not initialized",
                "configured": False
            }
        
        try:
            # Try to fetch account info
            account = self.client.api.accounts(self.settings.twilio_account_sid).fetch()
            
            return {
                "status": "success",
                "message": "Connection successful",
                "configured": True,
                "account_sid": account.sid,
                "account_name": account.friendly_name
            }
            
        except TwilioException as e:
            return {
                "status": "error",
                "message": f"Connection failed: {e}",
                "configured": True
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"Unexpected error: {e}",
                "configured": True
            }


class NotificationQueue:
    """
    Queue for managing notification delivery with rate limiting
    """
    
    def __init__(self, notifier: WhatsAppNotifier):
        self.notifier = notifier
        self.settings = get_settings()
        self.queue: asyncio.Queue = asyncio.Queue()
        self.is_processing = False
        
    async def add_notification(
        self,
        phone: str,
        item: GenericItem,
        filter_name: Optional[str] = None
    ):
        """Add a notification to the queue"""
        notification = {
            "type": "item",
            "phone": phone,
            "item": item,
            "filter_name": filter_name,
            "timestamp": datetime.now()
        }
        
        await self.queue.put(notification)
        
        # Start processing if not already running
        if not self.is_processing:
            asyncio.create_task(self._process_queue())
    
    async def add_custom_notification(self, phone: str, message: str):
        """Add a custom notification to the queue"""
        notification = {
            "type": "custom",
            "phone": phone,
            "message": message,
            "timestamp": datetime.now()
        }
        
        await self.queue.put(notification)
        
        if not self.is_processing:
            asyncio.create_task(self._process_queue())
    
    async def _process_queue(self):
        """Process notifications from the queue with rate limiting"""
        if self.is_processing:
            return
            
        self.is_processing = True
        
        try:
            while not self.queue.empty():
                notification = await self.queue.get()
                
                try:
                    if notification["type"] == "item":
                        await self.notifier.send_item_notification(
                            notification["phone"],
                            notification["item"],
                            notification["filter_name"]
                        )
                    elif notification["type"] == "custom":
                        await self.notifier.send_custom_message(
                            notification["phone"],
                            notification["message"]
                        )
                    
                    # Rate limiting delay
                    await asyncio.sleep(1)  # 1 second between messages
                    
                except Exception as e:
                    logger.error(f"Error processing notification: {e}")
                
                self.queue.task_done()
                
        finally:
            self.is_processing = False


# Global instances
whatsapp_notifier = WhatsAppNotifier()
notification_queue = NotificationQueue(whatsapp_notifier)


def get_notifier() -> WhatsAppNotifier:
    """Get the global WhatsApp notifier instance"""
    return whatsapp_notifier


def get_notification_queue() -> NotificationQueue:
    """Get the global notification queue instance"""
    return notification_queue


# Example usage and testing
async def test_notification():
    """Test function for notifications"""
    from database import GenericItem
    
    # Create a test item
    test_item = GenericItem(
        id=1,
        title="Test Product",
        price=99.99,
        category="Electronics",
        description="This is a test product for notification testing",
        url="https://example.com/product/1",
        timestamp=datetime.now()
    )
    
    # Send test notification
    result = await whatsapp_notifier.send_item_notification(
        "+1234567890",  # Replace with your test phone number
        test_item,
        "Test Filter"
    )
    
    print(f"Notification result: {result}")


if __name__ == "__main__":
    # Test the notifier
    asyncio.run(test_notification())