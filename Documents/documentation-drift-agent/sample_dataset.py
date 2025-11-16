"""
Sample dataset generator for Documentation Drift Agent
Run this to populate your database with realistic test data
"""

import asyncio
from datetime import datetime, timedelta
from backend.database.db import SessionLocal, init_db
from backend.database import models
import uuid

def create_sample_data():
    """Create sample documents, updates, and drift scores"""
    
    db = SessionLocal()
    
    # Initialize DB
    init_db()
    
    print("📝 Creating sample documents...")
    
    # Sample Document 1: API Documentation
    doc1 = models.Document(
        id=str(uuid.uuid4()),
        title="REST API Documentation",
        category="API",
        content="""# REST API Documentation

## Authentication
Use Bearer tokens in the Authorization header.

