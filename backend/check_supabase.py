import os
import sys

# Load environment variables if needed
from dotenv import load_dotenv
load_dotenv(override=True)

from services.supabase_client import db_service
from config import settings

def main():
    print(f"Supabase enabled in settings: {settings.supabase_enabled}")
    if not settings.supabase_enabled:
        print("URL:", settings.supabase_url)
        print("Key:", settings.supabase_key[:5] + "..." if settings.supabase_key else None)
        return

    connected = db_service.verify_connection()
    print(f"Connection verified: {connected}")
    
    if not connected:
        print("Could not connect to Supabase.")
        return
        
    jobs = db_service.list_all_jobs()
    print(f"\nFound {len(jobs)} jobs in Supabase.")
    
    for job in jobs:
        print(f"- Job: {job['title']} (ID: {job['id']})")
        candidates = db_service.list_candidates(job['id'])
        print(f"  -> Found {len(candidates)} evaluations/candidates for this job.")
        for cand in candidates:
            print(f"     * Candidate: {cand.get('name', 'Unknown')} - Score: {cand.get('score_global')} - Statut: {cand.get('statut')}")

if __name__ == '__main__':
    main()
