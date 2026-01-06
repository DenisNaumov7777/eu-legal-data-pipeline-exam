"""
EU Legal Documents Data Transformer
Transforms raw HTML legal documents into structured format for RAG/LLM training
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from bs4 import BeautifulSoup
from datetime import datetime
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class LegalArticle:
    """Structured representation of a legal article"""
    document_id: str
    document_name: str
    article_number: str
    article_title: str
    article_text: str
    recitals: Optional[List[str]]
    language: str
    source_url: str
    processing_date: str
    hierarchy_level: str  # 'chapter', 'section', 'article'
    parent_chapter: Optional[str]
    parent_section: Optional[str]


@dataclass
class LegalChunk:
    """Chunk for RAG system with context"""
    chunk_id: str
    text: str
    metadata: Dict
    embedding_ready: bool = False


class EULegalTransformer:
    """Transform EU legal HTML documents into structured, RAG-ready format"""
    
    def __init__(self, raw_dir: Path, processed_dir: Path):
        self.raw_dir = Path(raw_dir)
        self.processed_dir = Path(processed_dir)
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories for different output formats
        self.articles_dir = self.processed_dir / "articles"
        self.chunks_dir = self.processed_dir / "chunks"
        self.search_index_dir = self.processed_dir / "search_index"
        
        for dir_path in [self.articles_dir, self.chunks_dir, self.search_index_dir]:
            dir_path.mkdir(exist_ok=True)
    
    def parse_html_document(self, html_path: Path, meta_path: Path) -> List[LegalArticle]:
        """Parse HTML and extract structured articles"""
        
        with open(html_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        with open(meta_path, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        
        soup = BeautifulSoup(html_content, 'html.parser')
        articles = []
        
        # Find all articles (EU documents typically use specific tags)
        # Pattern varies: <div class="eli-subdivision">, <p class="sti-art">
        article_elements = soup.find_all(['div', 'p'], 
                                        class_=re.compile(r'(eli-subdivision|sti-art|article)'))
        
        current_chapter = None
        current_section = None
        
        for element in article_elements:
            # Detect hierarchy
            if 'chapter' in element.get('class', []):
                current_chapter = self._extract_text(element)
                continue
            
            if 'section' in element.get('class', []):
                current_section = self._extract_text(element)
                continue
            
            # Extract article
            article_num = self._extract_article_number(element)
            if article_num:
                article = LegalArticle(
                    document_id=metadata['celex'],
                    document_name=metadata['document_name'],
                    article_number=article_num,
                    article_title=self._extract_article_title(element),
                    article_text=self._extract_article_text(element),
                    recitals=None,  # Parse separately
                    language=metadata['language'],
                    source_url=metadata['source_url'],
                    processing_date=datetime.now().isoformat(),
                    hierarchy_level='article',
                    parent_chapter=current_chapter,
                    parent_section=current_section
                )
                articles.append(article)
        
        logger.info(f"Extracted {len(articles)} articles from {html_path.name}")
        return articles
    
    def _extract_text(self, element) -> str:
        """Clean text extraction"""
        return element.get_text(strip=True, separator=' ')
    
    
    
    def _extract_article_number(self, element) -> Optional[str]:
        """Extract article number supporting EN, DE, FR, ES, IT"""
        text = element.get_text()
    
        # Support: Article (EN/FR), Artikel (DE), Artículo (ES), Articolo (IT)
        pattern = r'(Article|Artikel|Artículo|Articolo|Art\.)\s+(\d+[a-z]?)'
    
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(2) if match else None
    
    def _extract_article_title(self, element) -> str:
        """Extract article title/heading"""
        title_elem = element.find(['strong', 'b', 'em'])
        return title_elem.get_text(strip=True) if title_elem else ""
    
    def _extract_article_text(self, element) -> str:
        """Extract full article text, cleaned"""
        # Remove title elements to avoid duplication
        text = element.get_text(separator='\n', strip=True)
        # Clean multiple newlines
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text
    
    def create_rag_chunks(self, articles: List[LegalArticle], 
                         chunk_size: int = 512, 
                         overlap: int = 50) -> List[LegalChunk]:
        """
        Create overlapping chunks optimized for RAG retrieval
        Chunk size: ~512 tokens (approximately 400 words)
        """
        chunks = []
        
        for article in articles:
            # Create context-rich text
            full_text = f"""
Document: {article.document_name}
Article {article.article_number}: {article.article_title}
{article.article_text}
            """.strip()
            
            # Split into sentences for better chunking
            sentences = re.split(r'(?<=[.!?])\s+', full_text)
            
            current_chunk = []
            current_length = 0
            
            for sentence in sentences:
                sentence_length = len(sentence.split())
                
                if current_length + sentence_length > chunk_size:
                    # Save current chunk
                    chunk_text = ' '.join(current_chunk)
                    chunk_id = f"{article.document_id}_{article.article_number}_{len(chunks)}"
                    
                    chunk = LegalChunk(
                        chunk_id=chunk_id,
                        text=chunk_text,
                        metadata={
                            'document_name': article.document_name,
                            'article_number': article.article_number,
                            'article_title': article.article_title,
                            'language': article.language,
                            'source_url': article.source_url,
                            'chapter': article.parent_chapter,
                            'section': article.parent_section
                        }
                    )
                    chunks.append(chunk)
                    
                    # Keep overlap
                    overlap_sentences = current_chunk[-2:] if len(current_chunk) >= 2 else current_chunk
                    current_chunk = overlap_sentences + [sentence]
                    current_length = sum(len(s.split()) for s in current_chunk)
                else:
                    current_chunk.append(sentence)
                    current_length += sentence_length
            
            # Add remaining chunk
            if current_chunk:
                chunk_text = ' '.join(current_chunk)
                chunk_id = f"{article.document_id}_{article.article_number}_{len(chunks)}"
                chunk = LegalChunk(
                    chunk_id=chunk_id,
                    text=chunk_text,
                    metadata={
                        'document_name': article.document_name,
                        'article_number': article.article_number,
                        'article_title': article.article_title,
                        'language': article.language,
                        'source_url': article.source_url,
                        'chapter': article.parent_chapter,
                        'section': article.parent_section
                    }
                )
                chunks.append(chunk)
        
        logger.info(f"Created {len(chunks)} RAG chunks from {len(articles)} articles")
        return chunks
    
    def save_structured_data(self, articles: List[LegalArticle], 
                            chunks: List[LegalChunk],
                            document_name: str):
        """Save processed data in multiple formats"""
        
        # 1. Save articles as JSON (for reference)
        articles_file = self.articles_dir / f"{document_name}_articles.json"
        with open(articles_file, 'w', encoding='utf-8') as f:
            json.dump([asdict(a) for a in articles], f, ensure_ascii=False, indent=2)
        
        # 2. Save RAG chunks as JSONL (for vector DB ingestion)
        chunks_file = self.chunks_dir / f"{document_name}_chunks.jsonl"
        with open(chunks_file, 'w', encoding='utf-8') as f:
            for chunk in chunks:
                f.write(json.dumps(asdict(chunk), ensure_ascii=False) + '\n')
        
        # 3. Create searchable index (simple keyword-based for now)
        index = self._create_search_index(chunks)
        index_file = self.search_index_dir / f"{document_name}_index.json"
        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(index, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Saved structured data for {document_name}")
    
    def _create_search_index(self, chunks: List[LegalChunk]) -> Dict:
        """Create keyword-based search index"""
        index = {
            'chunks_count': len(chunks),
            'documents': {},
            'keywords': {}
        }
        
        for chunk in chunks:
            doc_name = chunk.metadata['document_name']
            if doc_name not in index['documents']:
                index['documents'][doc_name] = []
            index['documents'][doc_name].append(chunk.chunk_id)
            
            # Extract keywords (simple approach)
            words = re.findall(r'\b[a-z]{4,}\b', chunk.text.lower())
            for word in set(words):
                if word not in index['keywords']:
                    index['keywords'][word] = []
                index['keywords'][word].append(chunk.chunk_id)
        
        return index
    
    def process_all_documents(self):
        """Main processing pipeline"""
        html_files = list(self.raw_dir.glob("*.html"))
        
        logger.info(f"Found {len(html_files)} HTML files to process")
        
        for html_file in html_files:
            meta_file = html_file.with_suffix('.meta.json')
            
            if not meta_file.exists():
                logger.warning(f"Metadata file missing for {html_file.name}")
                continue
            
            try:
                # Extract articles
                articles = self.parse_html_document(html_file, meta_file)
                
                if not articles:
                    logger.warning(f"No articles extracted from {html_file.name}")
                    continue
                
                # Create RAG chunks
                chunks = self.create_rag_chunks(articles)
                
                # Save all formats
                doc_name = html_file.stem
                self.save_structured_data(articles, chunks, doc_name)
                
            except Exception as e:
                logger.error(f"Error processing {html_file.name}: {e}")
        
        logger.info("✅ All documents processed successfully")


def main():
    """Run the transformation pipeline"""
    raw_dir = Path("data/raw")
    processed_dir = Path("data/processed")
    
    transformer = EULegalTransformer(raw_dir, processed_dir)
    transformer.process_all_documents()
    
    logger.info(f"""
    ✅ Data transformation complete!
    
    Output structure:
    - data/processed/articles/     → Structured articles (JSON)
    - data/processed/chunks/       → RAG-ready chunks (JSONL)
    - data/processed/search_index/ → Keyword search indices
    """)


if __name__ == "__main__":
    main()