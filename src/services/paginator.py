"""Paginator - Divides content into reading pages"""
from typing import List
from src.models.schemas import BookStructure, ChapterContent, ContinuumPage, PageContent

# Pagination limits (from ADR-002)
MAX_PARAGRAPHS_PER_PAGE = 5
MAX_WORDS_PER_PAGE = 300

class Paginator:
    """Divides book content into reading pages"""
    
    def __init__(self, max_paragraphs: int = MAX_PARAGRAPHS_PER_PAGE, 
                 max_words: int = MAX_WORDS_PER_PAGE):
        self.max_paragraphs = max_paragraphs
        self.max_words = max_words
    
    def paginate(self, book: BookStructure, included_chapters: List[int] = None) -> List[ContinuumPage]:
        """
        Divide book into reading pages.
        
        Args:
            book: Parsed book structure
            included_chapters: List of chapter indices to include (None = all)
        
        Returns:
            List of ContinuumPage objects
        """
        pages = []
        page_number = 0
        global_paragraph_id = 0
        
        for chapter_idx, chapter in enumerate(book.chapters):
            # Skip if not in included list
            if included_chapters is not None and chapter_idx not in included_chapters:
                continue
            
            # Current page accumulator
            current_content = []
            current_word_count = 0
            
            for para_idx, paragraph in enumerate(chapter.paragraphs):
                word_count = len(paragraph.split())
                
                # Check if we need a new page
                need_new_page = (
                    len(current_content) >= self.max_paragraphs or
                    (current_word_count + word_count) > self.max_words
                )
                
                if need_new_page and current_content:
                    # Save current page
                    pages.append(ContinuumPage(
                        page_number=page_number,
                        chapter_index=chapter_idx,
                        chapter_name=chapter.name,
                        content=current_content
                    ))
                    page_number += 1
                    current_content = []
                    current_word_count = 0
                
                # Add paragraph to current page
                current_content.append(PageContent(
                    id=f"p{global_paragraph_id}",
                    type="text",
                    text=paragraph,
                    style="normal"
                ))
                current_word_count += word_count
                global_paragraph_id += 1
            
            # Don't forget the last page of the chapter
            if current_content:
                pages.append(ContinuumPage(
                    page_number=page_number,
                    chapter_index=chapter_idx,
                    chapter_name=chapter.name,
                    content=current_content
                ))
                page_number += 1
        
        return pages
    
    def get_text_for_tts(self, pages: List[ContinuumPage]) -> str:
        """
        Extract all text for TTS processing.
        Returns one paragraph per line (for AENEAS).
        """
        lines = []
        for page in pages:
            for block in page.content:
                if block.type == "text":
                    lines.append(block.text)
        return '\n'.join(lines)
    
    def get_paragraphs_flat(self, pages: List[ContinuumPage]) -> List[dict]:
        """
        Get flat list of paragraphs with page info.
        Useful for sync mapping.
        """
        result = []
        for page in pages:
            for idx, block in enumerate(page.content):
                if block.type == "text":
                    result.append({
                        "id": block.id,
                        "page": page.page_number,
                        "paragraph_index": idx,
                        "text": block.text
                    })
        return result


# Singleton instance
paginator = Paginator()
