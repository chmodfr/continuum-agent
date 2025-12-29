"""TTS Service - Piper TTS with GPU support"""
import subprocess
import time
import json
from pathlib import Path
from typing import Optional, Callable, List
from pydub import AudioSegment

from src.config import settings

class PiperTTS:
    """Piper TTS engine wrapper"""
    
    def __init__(self, model_path: Path = None, use_gpu: bool = True):
        self.use_gpu = use_gpu
        self.model_path = model_path or self._find_default_model()
        
    def _find_default_model(self) -> Path:
        """Find first available .onnx model"""
        onnx_files = list(settings.models_dir.rglob("*.onnx"))
        if not onnx_files:
            raise FileNotFoundError(
                f"No .onnx model found in {settings.models_dir}. "
                "Download voices from: https://github.com/rhasspy/piper#voices"
            )
        return onnx_files[0]
    
    @staticmethod
    def list_available_voices() -> List[dict]:
        """List all available Piper voices in models directory"""
        voices = []
        for onnx_file in settings.models_dir.rglob("*.onnx"):
            # Try to find corresponding .json config
            json_file = onnx_file.with_suffix(".onnx.json")
            
            voice_info = {
                "id": onnx_file.stem,
                "name": onnx_file.stem.replace("-", " ").replace("_", " ").title(),
                "path": str(onnx_file),
                "language": "unknown",
                "quality": "unknown",
                "sample_rate": 22050
            }
            
            if json_file.exists():
                try:
                    with open(json_file, 'r') as f:
                        config = json.load(f)
                        voice_info["language"] = config.get("language", {}).get("code", "unknown")
                        voice_info["quality"] = config.get("quality", "unknown")
                        voice_info["sample_rate"] = config.get("audio", {}).get("sample_rate", 22050)
                except:
                    pass
            
            voices.append(voice_info)
        
        return sorted(voices, key=lambda x: x["name"])
    
    def _generate_chunk(self, text: str, output_file: Path) -> bool:
        """Generate audio for a single text chunk"""
        cmd = ["piper", "--model", str(self.model_path), "--output_file", str(output_file)]
        
        if self.use_gpu:
            cmd.append("--cuda")
        
        try:
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            stdout, stderr = process.communicate(input=text.encode('utf-8'), timeout=60)
            
            if process.returncode != 0:
                print(f"Piper error: {stderr.decode()}")
                return False
            return True
            
        except subprocess.TimeoutExpired:
            process.kill()
            print("TTS timeout")
            return False
        except Exception as e:
            print(f"TTS error: {e}")
            return False
    
    def generate_preview(self, text: str = None) -> Optional[bytes]:
        """
        Generate a short audio preview.
        Returns MP3 bytes or None on failure.
        """
        if not text:
            text = "Ola! Este e um teste de voz do Piper TTS. Como voce pode ouvir, a qualidade e muito boa."
        
        temp_wav = settings.output_dir / "_preview_temp.wav"
        temp_mp3 = settings.output_dir / "_preview_temp.mp3"
        
        try:
            if self._generate_chunk(text, temp_wav):
                # Convert to MP3
                audio = AudioSegment.from_wav(str(temp_wav))
                audio.export(str(temp_mp3), format="mp3", bitrate="128k")
                
                with open(temp_mp3, 'rb') as f:
                    return f.read()
        finally:
            temp_wav.unlink(missing_ok=True)
            temp_mp3.unlink(missing_ok=True)
        
        return None
    
    def generate_audiobook(
        self,
        paragraphs: List[str],
        output_path: Path,
        progress_callback: Optional[Callable[[int, int, str], bool]] = None
    ) -> dict:
        """
        Generate complete audiobook from paragraphs.
        
        Args:
            paragraphs: List of text paragraphs
            output_path: Path for output MP3
            progress_callback: Optional callback(current, total, message) -> continue?
        
        Returns:
            dict with metadata (duration, blocks info)
        """
        temp_dir = output_path.parent / "_temp_audio"
        temp_dir.mkdir(exist_ok=True)
        
        all_segments = []
        blocks_info = []
        
        # Silences
        paragraph_silence = AudioSegment.silent(duration=600)  # 0.6s
        
        current_time_ms = 0
        total = len(paragraphs)
        
        start_time = time.time()
        
        for idx, text in enumerate(paragraphs):
            if not text.strip():
                continue
            
            # Progress callback
            if progress_callback:
                if not progress_callback(idx + 1, total, f"Gerando audio {idx+1}/{total}"):
                    # Cancelled
                    break
            
            temp_wav = temp_dir / f"chunk_{idx}.wav"
            
            if self._generate_chunk(text, temp_wav):
                segment = AudioSegment.from_wav(str(temp_wav))
                all_segments.append(segment)
                all_segments.append(paragraph_silence)
                
                duration_ms = len(segment) + len(paragraph_silence)
                
                blocks_info.append({
                    "index": idx,
                    "text_preview": text[:50],
                    "start_time_ms": current_time_ms,
                    "duration_ms": duration_ms
                })
                
                current_time_ms += duration_ms
                
                # Cleanup temp file
                temp_wav.unlink()
        
        # Combine and export
        if all_segments:
            final_audio = sum(all_segments)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            final_audio.export(str(output_path), format="mp3", bitrate="192k")
        
        # Cleanup temp dir
        try:
            temp_dir.rmdir()
        except:
            pass
        
        return {
            "duration_seconds": current_time_ms / 1000.0,
            "total_blocks": len(blocks_info),
            "blocks": blocks_info,
            "generation_time_seconds": time.time() - start_time
        }


def create_tts(model_path: Path = None, use_gpu: bool = True) -> PiperTTS:
    """Factory function to create TTS instance"""
    return PiperTTS(model_path, use_gpu)
