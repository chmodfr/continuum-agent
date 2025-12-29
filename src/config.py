"""Configuration settings"""
from pathlib import Path
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8001
    debug: bool = True
    
    # Directories
    input_dir: Path = Path("input")
    output_dir: Path = Path("output")
    models_dir: Path = Path("models")
    fonts_dir: Path = Path("src/static/fonts")
    
    # TTS
    default_tts_voice: str = "pt_BR-faber-medium"
    
    # X4 defaults
    x4_width: int = 480
    x4_height: int = 800
    
    # Continuum Server
    server_url: str = "http://localhost:8000"
    
    class Config:
        env_file = ".env"

settings = Settings()

# Ensure directories exist
settings.input_dir.mkdir(exist_ok=True)
settings.output_dir.mkdir(exist_ok=True)
settings.models_dir.mkdir(exist_ok=True)
