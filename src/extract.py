import requests
import time 
from pathlib import Path
import json
from datetime import datetime, timezone
from typing import Dict, List
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
BASE_URL = "https://eur-lex.europa.eu/legal-content/{lang}/TXT/HTML/?uri="
LANGUAGES = ["EN", "DE", "FR", "ES", "IT"]
DOCS = {
    "gdpr": "CELEX:32016R0679",
    "ai_act": "CELEX:32024R1689",
    "digital_service": "CELEX:32022R2065",
    "digital_markets": "CELEX:32022R1925"
}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}
RAW_DIR = Path("data/raw")
REQUEST_DELAY = 2  
TIMEOUT = 15


def ensure_directory_exists(directory: Path) -> None:
    """Creates directory if it doesn't exist."""
    directory.mkdir(parents=True, exist_ok=True)


def file_exists(file_path: Path) -> bool:
    """Checks if file exists and is not empty."""
    return file_path.exists() and file_path.stat().st_size > 0


def build_url(lang: str, celex: str) -> str:
    """Builds URL for document download."""
    return BASE_URL.format(lang=lang) + celex


def download_document(url: str, timeout: int = TIMEOUT) -> str:
    """
    Downloads document from URL.
    
    Args:
        url: Document URL
        timeout: Request timeout
        
    Returns:
        Document content
        
    Raises:
        requests.RequestException: On download error
    """
    response = requests.get(url, headers=HEADERS, timeout=timeout)
    response.raise_for_status()
    response.encoding = 'utf-8'
    return response.text


def save_html(content: str, file_path: Path) -> None:
    """Saves HTML content to file."""
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)


def save_metadata(metadata: Dict, file_path: Path) -> None:
    """Saves metadata to JSON file."""
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)


def create_metadata(name: str, celex: str, lang: str, url: str, content: str) -> Dict:
    """Creates metadata dictionary for document."""
    return {
        "document_name": name,
        "celex": celex,
        "language": lang,
        "source_url": url,
        "downloaded_at": datetime.now(timezone.utc).isoformat(),
        "file_size_kb": round(len(content) / 1024, 2)
    }


def process_document(name: str, celex: str, lang: str) -> bool:
    """
    Processes single document: checks, downloads and saves.
    
    Returns:
        True if document was downloaded, False if skipped
    """
    file_id = f"{name}_{lang.lower()}"
    html_path = RAW_DIR / f"{file_id}.html"
    meta_path = RAW_DIR / f"{file_id}.meta.json"
    
    # Check if exists
    if file_exists(html_path):
        logger.info(f"⏩ {file_id} already exists. Skipping.")
        return False
    
    # Download
    url = build_url(lang, celex)
    
    try:
        logger.info(f"📥 Downloading {file_id}...")
        content = download_document(url)
        
        # Save
        save_html(content, html_path)
        metadata = create_metadata(name, celex, lang, url, content)
        save_metadata(metadata, meta_path)
        
        logger.info(f"✅ Saved {file_id}.html ({metadata['file_size_kb']} KB)")
        return True
        
    except requests.Timeout:
        logger.error(f"❌ Timeout downloading {file_id}")
    except requests.HTTPError as e:
        logger.error(f"❌ HTTP error downloading {file_id}: {e.response.status_code}")
    except requests.RequestException as e:
        logger.error(f"❌ Network error downloading {file_id}: {e}")
    except IOError as e:
        logger.error(f"❌ File I/O error for {file_id}: {e}")
    except Exception as e:
        logger.error(f"❌ Unexpected error downloading {file_id}: {e}")
    
    return False


def main():
    """Main script function."""
    ensure_directory_exists(RAW_DIR)
    
    total_docs = len(DOCS) * len(LANGUAGES)
    logger.info(f"🚀 Starting download of {total_docs} documents...\n")
    
    downloaded_count = 0
    skipped_count = 0
    
    for lang in LANGUAGES:
        logger.info(f"--- Language: {lang} ---")
        
        for name, celex in DOCS.items():
            was_downloaded = process_document(name, celex, lang)
            
            if was_downloaded:
                downloaded_count += 1
                time.sleep(REQUEST_DELAY)
            else:
                skipped_count += 1
    
    # Final statistics
    logger.info(f"\n✨ All tasks finished!")
    logger.info(f"📊 Downloaded: {downloaded_count}, Skipped: {skipped_count}")
    logger.info(f"📁 Check your '{RAW_DIR}' folder.")


if __name__ == "__main__":
    main()