"""Output Service - Packages everything into Continuum format"""
import json
import shutil
import zipfile
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from src.models.schemas import (
    BookStructure, ContinuumMeta, ContinuumPage, ContinuumSync,
    BookStats, AudioInfo, FormatsInfo, NavigationItem
)

class OutputGenerator:
    """Generates Continuum-compatible output"""
    
    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_meta(
        self,
        book_id: str,
        book: BookStructure,
        pages: List[ContinuumPage],
        audio_info: Optional[dict] = None
    ) -> ContinuumMeta:
        """Generate meta.json content"""
        
        # Calculate stats
        total_words = sum(
            len(block.text.split())
            for page in pages
            for block in page.content
            if block.type == "text"
        )
        
        stats = BookStats(
            total_pages=len(pages),
            total_chapters=len(set(p.chapter_index for p in pages)),
            total_paragraphs=sum(len(p.content) for p in pages),
            total_words=total_words,
            estimated_reading_hours=total_words / 15000  # ~250 words/min
        )
        
        # Audio info
        audio = AudioInfo()
        if audio_info:
            audio.has_audio = True
            audio.duration_seconds = audio_info.get('duration_seconds', 0)
            audio.tts_engine = "piper"
            audio.tts_voice = audio_info.get('voice', '')
        
        # Formats
        formats = FormatsInfo(
            web=True,
            audio=audio.has_audio
        )
        
        # Update navigation with page numbers
        navigation = []
        for nav in book.navigation:
            # Find first page of this chapter
            for page in pages:
                if page.chapter_index == nav.chapter_index:
                    navigation.append(NavigationItem(
                        label=nav.label,
                        chapter_index=nav.chapter_index,
                        page=page.page_number,
                        audio_start=0.0  # Will be updated with sync
                    ))
                    break
        
        return ContinuumMeta(
            id=book_id,
            title=book.title,
            author=book.author,
            language=book.language,
            cover=book.cover_path,
            copyright=book.copyright,
            navigation=navigation,
            stats=stats,
            audio=audio,
            formats=formats
        )
    
    def save_pages(self, book_id: str, pages: List[ContinuumPage]) -> Path:
        """Save all pages as JSON files"""
        book_dir = self.output_dir / book_id
        pages_dir = book_dir / "pages"
        pages_dir.mkdir(parents=True, exist_ok=True)
        
        for page in pages:
            page_path = pages_dir / f"{page.page_number}.json"
            with open(page_path, 'w', encoding='utf-8') as f:
                json.dump(page.model_dump(), f, ensure_ascii=False, indent=2)
        
        return pages_dir
    
    def save_meta(self, book_id: str, meta: ContinuumMeta) -> Path:
        """Save meta.json"""
        book_dir = self.output_dir / book_id
        book_dir.mkdir(parents=True, exist_ok=True)
        
        meta_path = book_dir / "meta.json"
        with open(meta_path, 'w', encoding='utf-8') as f:
            json.dump(meta.model_dump(), f, ensure_ascii=False, indent=2)
        
        return meta_path
    
    def save_sync(self, book_id: str, sync: ContinuumSync) -> Path:
        """Save sync.json"""
        book_dir = self.output_dir / book_id
        book_dir.mkdir(parents=True, exist_ok=True)
        
        sync_path = book_dir / "sync.json"
        with open(sync_path, 'w', encoding='utf-8') as f:
            json.dump(sync.model_dump(), f, ensure_ascii=False, indent=2)
        
        return sync_path
    
    def save_progress(self, book_id: str) -> Path:
        """Create initial progress.json"""
        book_dir = self.output_dir / book_id
        book_dir.mkdir(parents=True, exist_ok=True)
        
        progress = {
            "schema_version": 1,
            "book_id": book_id,
            "rev": 0,
            "last_device": "agent",
            "last_sync": datetime.now().isoformat(),
            "position": {
                "page": 0,
                "paragraph": 0,
                "character": 0,
                "audio_time": 0.0
            },
            "percentage": 0.0
        }
        
        progress_path = book_dir / "progress.json"
        with open(progress_path, 'w', encoding='utf-8') as f:
            json.dump(progress, f, ensure_ascii=False, indent=2)
        
        return progress_path
    
    def create_zip(self, book_id: str) -> Path:
        """Package everything into a ZIP file"""
        book_dir = self.output_dir / book_id
        zip_path = self.output_dir / f"{book_id}.zip"
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for file_path in book_dir.rglob('*'):
                if file_path.is_file():
                    arcname = file_path.relative_to(book_dir)
                    zf.write(file_path, arcname)
        
        return zip_path
    
    def cleanup(self, book_id: str):
        """Remove temporary directory after ZIP created"""
        book_dir = self.output_dir / book_id
        if book_dir.exists():
            shutil.rmtree(book_dir)


def create_output_generator(output_dir: Path = None) -> OutputGenerator:
    """Factory function"""
    from src.config import settings
    return OutputGenerator(output_dir or settings.output_dir)
