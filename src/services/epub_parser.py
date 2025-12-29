"""EPUB Parser - Extracts structured content from EPUB files"""
import re
import hashlib
from pathlib import Path
from typing import Optional, Tuple
import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup

from src.models.schemas import BookStructure, ChapterContent, NavigationItem

class EPUBParser:
    """Parser for EPUB files"""
    
    def __init__(self):
        self.min_paragraph_length = 10
        
        # Patterns to detect front/back matter (for auto-suggestion)
        self.frontmatter_patterns = [
            r"^(capa|cover|titulo|title)$",
            r"^(indice|index|sumario|contents|toc)$",
            r"^(copyright|direitos|legal)$",
            r"^(dedicat|dedication)$",
            r"^(agradecimento|acknowledgment)$",
            r"^(prefacio|preface|introducao|introduction)$",
        ]
        
        self.backmatter_patterns = [
            r"^(sobre.*autor|about.*author)$",
            r"^(notas?|notes?)$",
            r"^(bibliografia|bibliography|referencias|references)$",
            r"^(apendice|appendix)$",
            r"^(glossario|glossary)$",
        ]
    
    def generate_book_id(self, epub_path: Path) -> str:
        """Generate unique book ID from file hash"""
        with open(epub_path, 'rb') as f:
            file_hash = hashlib.sha256(f.read()).hexdigest()
        return file_hash[:16]
    
    def clean_text(self, text: str) -> str:
        """Clean and normalize text for TTS"""
        # Multiple spaces
        text = re.sub(r'\s+', ' ', text)
        
        # Repeated punctuation
        text = re.sub(r'\.{2,}', '.', text)
        text = re.sub(r'\!{2,}', '!', text)
        text = re.sub(r'\?{2,}', '?', text)
        
        # Normalize dashes
        text = text.replace('â€”', ' - ')
        text = text.replace('â€“', ' - ')
        
        # Normalize quotes
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace(''', "'").replace(''', "'")
        
        # Remove special symbols
        text = re.sub(r'[Â©Â®â„¢]', '', text)
        
        # Space before punctuation
        text = re.sub(r'\s+([.,!?;:])', r'\1', text)
        
        return text.strip()
    
    def clean_chapter_name(self, name: str) -> str:
        """Clean chapter name for use as identifier"""
        name = re.sub(r'[^\w\s-]', '', name)
        name = re.sub(r'[-\s]+', '_', name)
        return name[:50] if name else "chapter"
    
    def is_frontmatter(self, chapter_name: str) -> bool:
        """Check if chapter is likely front matter"""
        name_lower = chapter_name.lower().strip()
        for pattern in self.frontmatter_patterns:
            if re.match(pattern, name_lower, re.IGNORECASE):
                return True
        return False
    
    def is_backmatter(self, chapter_name: str) -> bool:
        """Check if chapter is likely back matter"""
        name_lower = chapter_name.lower().strip()
        for pattern in self.backmatter_patterns:
            if re.match(pattern, name_lower, re.IGNORECASE):
                return True
        return False
    
    def extract_cover(self, book: epub.EpubBook, output_dir: Path) -> Optional[str]:
        """Extract cover image from EPUB"""
        # Try to get cover from metadata
        cover_id = None
        for item in book.get_metadata('OPF', 'cover'):
            if item:
                cover_id = item[0]
                break
        
        # Try to find cover image
        for item in book.get_items():
            if item.get_type() == ebooklib.ITEM_COVER:
                cover_path = output_dir / "cover.jpg"
                with open(cover_path, 'wb') as f:
                    f.write(item.get_content())
                return "cover.jpg"
            
            # Fallback: look for image with 'cover' in name
            if item.get_type() == ebooklib.ITEM_IMAGE:
                if 'cover' in item.get_name().lower():
                    ext = Path(item.get_name()).suffix or '.jpg'
                    cover_path = output_dir / f"cover{ext}"
                    with open(cover_path, 'wb') as f:
                        f.write(item.get_content())
                    return f"cover{ext}"
        
        return None
    
    def extract_paragraphs(self, soup: BeautifulSoup) -> list:
        """Extract paragraphs from HTML with multiple strategies"""
        paragraphs = []
        
        # Strategy 1: <p> tags
        for p in soup.find_all('p'):
            text = self.clean_text(p.get_text())
            if len(text) >= self.min_paragraph_length:
                paragraphs.append(text)
        
        # Strategy 2: If no <p>, try <div>
        if not paragraphs:
            for div in soup.find_all('div'):
                text = self.clean_text(div.get_text())
                if len(text) >= self.min_paragraph_length:
                    paragraphs.append(text)
        
        # Strategy 3: Split by lines
        if not paragraphs:
            full_text = soup.get_text()
            for line in full_text.split('\n'):
                text = self.clean_text(line)
                if len(text) >= self.min_paragraph_length:
                    paragraphs.append(text)
        
        # Strategy 4: Last resort - chunk the text
        if not paragraphs:
            full_text = self.clean_text(soup.get_text())
            if len(full_text) >= self.min_paragraph_length:
                chunk_size = 500
                for i in range(0, len(full_text), chunk_size):
                    chunk = full_text[i:i+chunk_size]
                    if len(chunk) >= self.min_paragraph_length:
                        paragraphs.append(chunk)
        
        return paragraphs
    
    def parse(self, epub_path: Path, temp_dir: Optional[Path] = None) -> BookStructure:
        """Parse EPUB and extract complete structure"""
        book = epub.read_epub(str(epub_path))
        
        # Extract metadata
        title = "Untitled"
        author = "Unknown"
        language = "pt_BR"
        
        # Title
        titles = book.get_metadata('DC', 'title')
        if titles:
            title = titles[0][0]
        
        # Author
        creators = book.get_metadata('DC', 'creator')
        if creators:
            author = creators[0][0]
        
        # Language
        languages = book.get_metadata('DC', 'language')
        if languages:
            lang = languages[0][0]
            language = lang if '_' in lang else f"{lang}_BR" if lang == 'pt' else lang
        
        # Extract cover if temp_dir provided
        cover_path = None
        if temp_dir:
            cover_path = self.extract_cover(book, temp_dir)
        
        # Extract chapters
        chapters = []
        chapter_names_seen = {}
        
        for item in book.get_items():
            if item.get_type() != ebooklib.ITEM_DOCUMENT:
                continue
            
            soup = BeautifulSoup(item.get_content(), 'html.parser')
            
            # Remove scripts, styles, nav
            for tag in soup(['script', 'style', 'nav']):
                tag.decompose()
            
            # Get chapter title
            title_tag = soup.find(['h1', 'h2', 'h3', 'h4'])
            if title_tag:
                chapter_name = title_tag.get_text().strip()
            else:
                chapter_name = Path(item.get_name()).stem
            
            chapter_name = self.clean_chapter_name(chapter_name)
            
            # Handle duplicates
            if chapter_name in chapter_names_seen:
                chapter_names_seen[chapter_name] += 1
                chapter_name = f"{chapter_name}_{chapter_names_seen[chapter_name]}"
            else:
                chapter_names_seen[chapter_name] = 1
            
            # Extract paragraphs
            paragraphs = self.extract_paragraphs(soup)
            
            if paragraphs:
                word_count = sum(len(p.split()) for p in paragraphs)
                
                # Auto-detect front/back matter
                include_in_audio = not (self.is_frontmatter(chapter_name) or self.is_backmatter(chapter_name))
                
                chapters.append(ChapterContent(
                    name=chapter_name,
                    paragraphs=paragraphs,
                    word_count=word_count,
                    include_in_audio=include_in_audio
                ))
        
        # Build navigation from chapters
        navigation = []
        for idx, chapter in enumerate(chapters):
            navigation.append(NavigationItem(
                label=chapter.name.replace('_', ' '),
                chapter_index=idx
            ))
        
        # Calculate totals
        total_paragraphs = sum(len(c.paragraphs) for c in chapters)
        total_words = sum(c.word_count for c in chapters)
        
        # Estimate audio duration (avg 150 words/minute)
        estimated_audio_minutes = total_words // 150
        
        return BookStructure(
            title=title,
            author=author,
            language=language,
            cover_path=cover_path,
            chapters=chapters,
            navigation=navigation,
            total_paragraphs=total_paragraphs,
            total_words=total_words,
            estimated_audio_minutes=estimated_audio_minutes
        )


# Singleton instance
parser = EPUBParser()
