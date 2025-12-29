"""Pydantic models for the Agent"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from enum import Enum

# ============================================
# EPUB Structure
# ============================================

class ChapterContent(BaseModel):
    """Content of a chapter"""
    name: str
    paragraphs: List[str]
    word_count: int = 0
    include_in_audio: bool = True

class NavigationItem(BaseModel):
    """Navigation/TOC entry"""
    label: str
    chapter_index: int
    page: int = 0
    audio_start: float = 0.0

class BookStructure(BaseModel):
    """Complete book structure after parsing"""
    title: str
    author: str
    language: str = "pt_BR"
    cover_path: Optional[str] = None
    copyright: Optional[str] = None
    chapters: List[ChapterContent]
    navigation: List[NavigationItem] = []
    
    # Stats
    total_paragraphs: int = 0
    total_words: int = 0
    estimated_audio_minutes: int = 0

# ============================================
# Processing Config
# ============================================

class TTSConfig(BaseModel):
    """TTS configuration"""
    engine: str = "piper"
    voice: str = "pt_BR-faber-medium"
    use_gpu: bool = True

class X4Profile(BaseModel):
    """X4 export profile"""
    name: str = "X4 (480x800) 1-bit"
    width: int = 480
    height: int = 800
    bpp: int = 1
    
    # Dithering
    dither_mode: str = "floyd_steinberg"
    threshold: float = 0.50
    error_diffusion: float = 0.70
    gamma: float = 1.00
    serpentine: bool = True
    
    # Font
    font_family: str = "serif"
    font_size: int = 20

class ProcessingConfig(BaseModel):
    """Full processing configuration"""
    book_id: Optional[str] = None
    
    # What to generate
    generate_web: bool = True
    generate_audio: bool = True
    
    # TTS settings
    tts: TTSConfig = TTSConfig()
    
    # X4 preview settings
    x4: X4Profile = X4Profile()
    
    # Chapters to include (by index)
    included_chapters: List[int] = []

# ============================================
# Output formats (Continuum compatible)
# ============================================

class AudioInfo(BaseModel):
    """Audio metadata"""
    has_audio: bool = False
    duration_seconds: float = 0
    tts_engine: str = "piper"
    tts_voice: str = ""

class FormatsInfo(BaseModel):
    """Available formats"""
    web: bool = True
    audio: bool = False
    x4: bool = False
    kindle: bool = False
    kobo: bool = False
    epub: bool = False

class BookStats(BaseModel):
    """Book statistics"""
    total_pages: int
    total_chapters: int
    total_paragraphs: int
    total_words: int
    estimated_reading_hours: float = 0

class ContinuumMeta(BaseModel):
    """meta.json for Continuum format"""
    schema_version: int = 1
    id: str
    title: str
    author: str
    language: str = "pt_BR"
    cover: Optional[str] = None
    copyright: Optional[str] = None
    
    navigation: List[NavigationItem] = []
    stats: BookStats
    audio: AudioInfo = AudioInfo()
    formats: FormatsInfo = FormatsInfo()

class PageContent(BaseModel):
    """Content block in a page"""
    id: str
    type: str = "text"
    text: str
    style: str = "normal"
    audio: Optional[Dict[str, float]] = None

class ContinuumPage(BaseModel):
    """page.json for Continuum format"""
    schema_version: int = 1
    page_number: int
    chapter_index: int
    chapter_name: str
    content: List[PageContent]

class SyncFragment(BaseModel):
    """Fragment in sync.json"""
    id: str
    page: int
    paragraph: int
    text: str
    begin: float
    end: float

class ContinuumSync(BaseModel):
    """sync.json for Continuum format"""
    schema_version: int = 1
    total_duration: float
    fragments: List[SyncFragment]

# ============================================
# Job status
# ============================================

class JobStatus(str, Enum):
    PENDING = "pending"
    PARSING = "parsing"
    GENERATING_AUDIO = "generating_audio"
    SYNCING = "syncing"
    PACKAGING = "packaging"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class ProcessingJob(BaseModel):
    """Job tracking"""
    job_id: str
    status: JobStatus = JobStatus.PENDING
    progress: float = 0.0
    message: str = ""
    
    # Result
    output_path: Optional[str] = None
    error: Optional[str] = None
