#!/usr/bin/env python3
"""
Database Initialization Script
"""

import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.postgres import init_db, create_tables, close_db


async def main():
    """Initialize Database"""
    print("🚀 Initializing Database...")
    
    try:
        # Init Connection Pool
        await init_db()
        print("✅ Database connection established")
        
        # Create Tables
        await create_tables()
        print("✅ Database tables created")
        
        print("\n✨ Database initialization complete!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
    
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(main())
