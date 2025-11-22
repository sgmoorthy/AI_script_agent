"""
Configuration Management
Handles all environment variables and application settings
"""
import os
from pathlib import Path
from typing import List
from dotenv import load_dotenv
from pydantic import BaseModel, Field

# Load environment variables
load_dotenv()

class Config(BaseModel):
    """Application configuration with validation"""
    
    # API Keys
    gemini_api_key: str = Field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""))
    github_token: str = Field(default_factory=lambda: os.getenv("GITHUB_TOKEN", ""))
    
    # Paths
    output_dir: Path = Field(default_factory=lambda: Path(os.getenv("OUTPUT_DIR", "./output")))
    log_dir: Path = Field(default_factory=lambda: Path(os.getenv("LOG_DIR", "./logs")))
    client_secret_path: Path = Field(default=Path("client_secret.json"))
    token_path: Path = Field(default=Path("token.json"))
    
    # Schedule
    schedule_time: str = Field(default_factory=lambda: os.getenv("SCHEDULE_TIME", "09:00"))
    
    # GitHub Configuration
    github_api_url: str = "https://api.github.com/search/repositories"
    github_lookback_days: int = Field(default_factory=lambda: int(os.getenv("GITHUB_LOOKBACK_DAYS", "30")))
    github_min_stars: int = Field(default_factory=lambda: int(os.getenv("GITHUB_MIN_STARS", "100")))
    github_topics: List[str] = Field(
        default_factory=lambda: os.getenv("GITHUB_TOPICS", "ai,agent,machine-learning").split(",")
    )
    
    # TTS Configuration
    tts_voice: str = Field(default_factory=lambda: os.getenv("TTS_VOICE", "en-US-ChristopherNeural"))
    
    # Video Configuration
    video_width: int = 1080
    video_height: int = 1920
    video_fps: int = 30
    video_privacy_status: str = Field(default_factory=lambda: os.getenv("VIDEO_PRIVACY_STATUS", "private"))
    
    # YouTube API Configuration
    youtube_api_service_name: str = "youtube"
    youtube_api_version: str = "v3"
    youtube_scopes: List[str] = Field(default=["https://www.googleapis.com/auth/youtube.upload"])
    
    def __init__(self, **data):
        super().__init__(**data)
        # Create directories if they don't exist
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)
    
    def validate_config(self) -> List[str]:
        """Validate required configuration and return list of errors"""
        errors = []
        
        if not self.gemini_api_key:
            errors.append("GEMINI_API_KEY not set in environment")
        
        if not self.client_secret_path.exists():
            errors.append(f"YouTube client_secret.json not found at {self.client_secret_path}")
        
        return errors

# Global config instance
config = Config()
