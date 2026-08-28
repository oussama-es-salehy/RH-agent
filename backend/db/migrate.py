"""
Script de migration — crée les tables dans Supabase via l'API SQL.
Exécuter une seule fois : python db/migrate.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from pathlib import Path
from config import settings

SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def run_migration():
    if not settings.supabase_enabled:
        print("[ERROR] SUPABASE_URL / SUPABASE_KEY non configurés dans .env")
        sys.exit(1)

    try:
        from supabase import create_client
    except ImportError:
        print("[ERROR] Module supabase manquant. Exécuter : pip install supabase>=2.0.0")
        sys.exit(1)

    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    client = create_client(settings.supabase_url, settings.supabase_key)

    print(f"Connexion à {settings.supabase_url} ...")

    # Supabase v2 : exécution SQL via rpc ou API REST postgres
    # On utilise l'API postgrest via une fonction RPC si disponible,
    # sinon on guide l'utilisateur pour l'exécution manuelle.
    try:
        # Tentative via psycopg (connexion directe PostgreSQL Supabase)
        import psycopg
        # L'URL de connexion directe Supabase = pooler port 5432
        project_ref = settings.supabase_url.split("//")[1].split(".")[0]
        db_url = (
            f"postgresql://postgres:{settings.supabase_key.split('_')[-1] if '_' in settings.supabase_key else 'postgres'}"
            f"@db.{project_ref}.supabase.co:5432/postgres"
        )
        with psycopg.connect(db_url) as conn:
            conn.execute(sql)
            conn.commit()
        print("[OK] Schéma créé via connexion directe PostgreSQL")
    except Exception as e:
        print(f"[INFO] Connexion directe non disponible ({e})")
        print()
        print("[INFO] Copiez-collez le SQL suivant dans l'éditeur SQL Supabase :")
        print(f"   https://supabase.com/dashboard/project/{settings.supabase_url.split('//')[1].split('.')[0]}/sql")
        print()
        print("-" * 60)
        print(sql)
        print("-" * 60)

    # Test de connexion post-migration
    try:
        res = client.table("jobs").select("id").limit(1).execute()
        print("[OK] Table 'jobs' accessible — migration réussie")
    except Exception as e:
        print(f"[WARNING] Vérifiez que les tables existent dans Supabase : {e}")


if __name__ == "__main__":
    run_migration()
