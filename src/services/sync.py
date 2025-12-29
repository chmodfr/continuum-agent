"""Sync Service - AENEAS text-audio synchronization"""
import json
from pathlib import Path
from typing import List, Optional

from src.models.schemas import SyncFragment, ContinuumSync

class AeneasSync:
    """AENEAS synchronization wrapper"""
    
    def __init__(self):
        self.language = "por"  # Portuguese
    
    def generate_sync(
        self,
        audio_path: Path,
        text_path: Path,
        output_path: Path
    ) -> Optional[ContinuumSync]:
        """
        Generate sync.json using AENEAS.
        
        Args:
            audio_path: Path to MP3 file
            text_path: Path to text file (one paragraph per line)
            output_path: Path for output sync.json
        
        Returns:
            ContinuumSync object or None on failure
        """
        try:
            from aeneas.executetask import ExecuteTask
            from aeneas.task import Task
            
            config_string = f"task_language={self.language}|is_text_type=plain|os_task_file_format=json"
            
            task = Task(config_string=config_string)
            task.audio_file_path_absolute = str(audio_path)
            task.text_file_path_absolute = str(text_path)
            task.sync_map_file_path_absolute = str(output_path)
            
            ExecuteTask(task).execute()
            
            # Load and convert to Continuum format
            return self._convert_aeneas_output(output_path)
            
        except ImportError:
            print("AENEAS not installed. Sync will be skipped.")
            return None
        except Exception as e:
            print(f"Sync error: {e}")
            return None
    
    def _convert_aeneas_output(self, aeneas_json_path: Path) -> ContinuumSync:
        """Convert AENEAS output to Continuum sync format"""
        with open(aeneas_json_path, 'r', encoding='utf-8') as f:
            aeneas_data = json.load(f)
        
        fragments = []
        total_duration = 0.0
        
        for frag in aeneas_data.get('fragments', []):
            begin = float(frag.get('begin', 0))
            end = float(frag.get('end', 0))
            text = ' '.join(frag.get('lines', []))
            
            # Extract page/paragraph from ID if available
            frag_id = frag.get('id', f"f{len(fragments)}")
            
            fragments.append(SyncFragment(
                id=frag_id,
                page=0,  # Will be updated later
                paragraph=len(fragments),
                text=text[:100],  # Preview only
                begin=begin,
                end=end
            ))
            
            total_duration = max(total_duration, end)
        
        return ContinuumSync(
            total_duration=total_duration,
            fragments=fragments
        )
    
    def map_sync_to_pages(
        self,
        sync: ContinuumSync,
        paragraphs_flat: List[dict]
    ) -> ContinuumSync:
        """
        Map sync fragments to page numbers.
        
        Args:
            sync: Sync data from AENEAS
            paragraphs_flat: Flat list of paragraphs with page info
        
        Returns:
            Updated ContinuumSync with page numbers
        """
        for idx, fragment in enumerate(sync.fragments):
            if idx < len(paragraphs_flat):
                para_info = paragraphs_flat[idx]
                fragment.page = para_info['page']
                fragment.id = para_info['id']
        
        return sync


# Singleton instance
sync_service = AeneasSync()
