import sqlite3
import json
from pathlib import Path
import logging
from typing import Optional
from contextlib import contextmanager

# Global logging configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@contextmanager
def get_db_connection(db_path: str):
    """
    Context manager for safe database operations.
    Handles commits on success and rollbacks on error.
    """
    conn = sqlite3.connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(f"Database transaction error: {e}")
        raise
    finally:
        conn.close()

def setup_database(db_path: str) -> None:
    """
    Initialize database schema with tables and performance indexes.
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        
        # Table for legal text chunks
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS legal_chunks (
                id TEXT PRIMARY KEY,
                document_name TEXT NOT NULL,
                article_number TEXT,
                language TEXT NOT NULL,
                text TEXT NOT NULL,
                source_url TEXT,
                metadata TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # NEW: Table to keep track of processed files to avoid re-processing
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS processed_files (
                file_name TEXT PRIMARY KEY,
                processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create indexes to speed up future search queries
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_lang ON legal_chunks(language)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_doc ON legal_chunks(document_name)')
        
        logger.info("✅ Database schema and indexes are ready")

def load_data(db_path: str, chunks_dir: str, batch_size: int = 1000) -> None:
    """
    Loads JSONL files into the database using batch processing.
    Skips files that are already marked as processed in the database.
    """
    chunks_path = Path(chunks_dir)
    if not chunks_path.exists():
        logger.error(f"Directory not found: {chunks_dir}")
        return

    # 1. Get the list of already processed files from the DB
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT file_name FROM processed_files")
        processed_files = {row[0] for row in cursor.fetchall()}

    chunk_files = list(chunks_path.glob("*.jsonl"))
    total_inserted = 0

    # 2. Process only new files
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        
        for file in chunk_files:
            if file.name in processed_files:
                logger.info(f"⏩ Skipping {file.name} (already processed)")
                continue

            logger.info(f"📥 Loading {file.name}...")
            batch = []
            
            try:
                with open(file, 'r', encoding='utf-8') as f:
                    for line in f:
                        data = json.loads(line)
                        
                        # Prepare data for batch insertion
                        batch.append((
                            data['chunk_id'],
                            data['metadata'].get('document_name', 'Unknown'),
                            data['metadata'].get('article_number'),
                            data['metadata'].get('language', 'unknown'),
                            data['text'],
                            data['metadata'].get('source_url'),
                            json.dumps(data['metadata'], ensure_ascii=False)
                        ))
                        
                        # Insert batch if size limit reached
                        if len(batch) >= batch_size:
                            cursor.executemany('''
                                INSERT OR REPLACE INTO legal_chunks 
                                (id, document_name, article_number, language, text, source_url, metadata)
                                VALUES (?, ?, ?, ?, ?, ?, ?)''', batch)
                            total_inserted += len(batch)
                            batch = []

                # Insert remaining records from the last batch
                if batch:
                    cursor.executemany('''
                        INSERT OR REPLACE INTO legal_chunks 
                        (id, document_name, article_number, language, text, source_url, metadata)
                        VALUES (?, ?, ?, ?, ?, ?, ?)''', batch)
                    total_inserted += len(batch)

                # Mark file as processed in the DB
                cursor.execute("INSERT INTO processed_files (file_name) VALUES (?)", (file.name,))
                
            except Exception as e:
                logger.error(f"❌ Failed to process {file.name}: {e}")
                continue

    logger.info(f"✨ Data load complete. New records inserted: {total_inserted}")

def get_stats(db_path: str) -> None:
    """
    Print quick statistics about the current state of the database.
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM legal_chunks")
        total = cursor.fetchone()[0]
        
        cursor.execute("SELECT language, COUNT(*) FROM legal_chunks GROUP BY language")
        stats = cursor.fetchall()
        
        print("\n" + "="*30)
        print(f"📊 DATABASE STATS:")
        print(f"Total Chunks: {total}")
        for lang, count in stats:
            print(f" - {lang}: {count}")
        print("="*30 + "\n")

if __name__ == "__main__":
    DB_FILE = "data/legal_vault.db"
    SOURCE_DIR = "data/processed/chunks"
    
    # Ensure data directory exists
    Path(DB_FILE).parent.mkdir(parents=True, exist_ok=True)
    
    setup_database(DB_FILE)
    load_data(DB_FILE, SOURCE_DIR)
    get_stats(DB_FILE)