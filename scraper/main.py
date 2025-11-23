"""
Scraper Main Entry Point

This is the main entry point for running the scraper system.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the current directory to Python path
sys.path.append(str(Path(__file__).parent))

from scheduler import ScraperScheduler
from config import load_config


async def main():
    """Main function to run the scraper"""
    print("Starting Generic Web Scraper...")
    
    # Load configuration
    config = load_config()
    print(f"Target URLs: {config.target_urls}")
    print(f"Schedule: Every {config.schedule_minutes} minutes")
    
    # Create and start scheduler
    scheduler = ScraperScheduler(config)
    
    try:
        await scheduler.start()
        
        # Keep running
        print("Scraper is running. Press Ctrl+C to stop.")
        while True:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        await scheduler.stop()
        print("Scraper stopped.")


if __name__ == "__main__":
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    # Run the scraper
    asyncio.run(main())