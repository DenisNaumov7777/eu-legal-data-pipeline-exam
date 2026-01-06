import sqlite3
import argparse
import logging

# Configure basic logging for the search utility
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

def run_legal_search(query: str, lang: str = 'EN', limit: int = 3):
    """
    Connects to the SQLite database and performs a keyword search 
    within the legal chunks table.
    """
    db_path = "data/legal_vault.db"
    
    try:
        # Establish connection to the local database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # SQL query using LIKE operator for partial matching
        # Filtered by language and limited to prevent terminal overflow
        sql = """
            SELECT document_name, article_number, text 
            FROM legal_chunks 
            WHERE language = ? AND text LIKE ?
            LIMIT ?
        """
        
        # Format the query with SQL wildcards (%)
        search_param = f'%{query}%'
        cursor.execute(sql, (lang.upper(), search_param, limit))
        results = cursor.fetchall()
        
        print(f"\n" + "="*50)
        print(f"🔍 SEARCH RESULTS FOR: '{query}' [Language: {lang.upper()}]")
        print("="*50)

        if not results:
            print(f"No results found for '{query}'.")
        else:
            for doc, art, text in results:
                print(f"\n📂 LAW: {doc.upper()}")
                print(f"🔢 ARTICLE: {art}")
                # Clean up text for preview (remove extra newlines)
                clean_text = text.replace('\n', ' ').strip()
                print(f"📝 SNIPPET: {clean_text[:250]}...")
                print("-" * 50)
                
    except sqlite3.Error as e:
        logger.error(f"❌ Database error: {e}")
    finally:
        # Ensure the connection is closed properly
        if conn:
            conn.close()

if __name__ == "__main__":
    # Set up command-line argument parsing
    # Allows running: python scripts/search_test.py --query "privacy" --lang "EN"
    parser = argparse.ArgumentParser(description="Query the EU Legal Knowledge Base")
    parser.add_argument("--query", type=str, help="Search term (e.g., 'compliance', 'penalty')")
    parser.add_argument("--lang", type=str, default="EN", help="Language code (EN, DE, FR, ES, IT)")
    parser.add_argument("--limit", type=int, default=3, help="Number of results to display")
    
    args = parser.parse_args()
    
    if args.query:
        # Run search based on user input
        run_legal_search(args.query, args.lang, args.limit)
    else:
        # Run default smoke tests if no arguments are provided
        print("💡 No query provided. Running default smoke tests...")
        run_legal_search("risk", "EN")
        run_legal_search("Datenschutz", "DE")