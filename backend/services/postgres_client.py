"""
Rétrocompatibilité — db_service pointe maintenant vers Supabase.
Tous les imports existants de postgres_client.db_service continuent de fonctionner.
"""
from services.supabase_client import db_service, SupabaseService

# Alias de compat
PostgresService = SupabaseService

__all__ = ["db_service", "PostgresService", "SupabaseService"]
