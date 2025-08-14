from supabase import create_client, Client
from typing import Optional
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Database configuration
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE") or os.getenv("SUPABASE_ANON_KEY")

# Initialize Supabase client
supabase_client: Optional[Client] = None

if SUPABASE_URL and SUPABASE_KEY:
    try:
        supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
        print("✓ Supabase client initialized successfully")
    except Exception as e:
        print(f"✗ Failed to initialize Supabase client: {e}")
        supabase_client = None
else:
    print("✗ Supabase client not initialized - missing credentials")
    print(f"SUPABASE_URL: {'✓ Set' if SUPABASE_URL else '✗ Not set'}")
    print(f"SUPABASE_KEY: {'✓ Set' if SUPABASE_KEY else '✗ Not set'}")

def get_supabase_client() -> Client:
    """Get the Supabase client instance"""
    if not supabase_client:
        raise Exception("Supabase client not initialized. Check your environment variables.")
    return supabase_client
