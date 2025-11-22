"""
Module 3: The Narrator (Text-to-Speech)
Converts script to high-quality speech using Edge TTS
"""
import logging
import asyncio
from pathlib import Path
from typing import Optional
import edge_tts
from config import config

logger = logging.getLogger(__name__)


class Narrator:
    """Generates high-quality text-to-speech audio using Edge TTS"""
    
    def __init__(self, voice: Optional[str] = None):
        """
        Initialize the narrator
        
        Args:
            voice: Voice name (e.g., 'en-US-ChristopherNeural')
                  If None, uses config default
        """
        self.voice = voice or config.tts_voice
        logger.info(f"Narrator initialized with voice: {self.voice}")
    
    async def _generate_speech_async(self, text: str, output_path: str) -> bool:
        """
        Async method to generate speech using edge-tts
        
        Args:
            text: Text to convert to speech
            output_path: Path to save the MP3 file
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Generating speech with {self.voice}")
            
            # Create TTS communication
            communicate = edge_tts.Communicate(text, self.voice)
            
            # Save to file
            await communicate.save(output_path)
            
            logger.info(f"Audio saved to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"TTS generation failed: {e}")
            return False
    
    def generate_speech(self, text: str, output_path: str) -> bool:
        """
        Synchronous wrapper for speech generation
        
        Args:
            text: Text to convert to speech
            output_path: Path to save the MP3 file
            
        Returns:
            True if successful, False otherwise
        """
        return asyncio.run(self._generate_speech_async(text, output_path))
    
    @staticmethod
    async def list_voices_async() -> list:
        """List all available voices"""
        voices = await edge_tts.list_voices()
        return voices
    
    @staticmethod
    def list_voices() -> list:
        """Synchronous wrapper to list available voices"""
        return asyncio.run(Narrator.list_voices_async())
    
    @staticmethod
    def get_recommended_voices() -> dict:
        """
        Get a curated list of recommended voices for different use cases
        
        Returns:
            Dict with voice categories and recommendations
        """
        return {
            "professional_male": [
                "en-US-ChristopherNeural",  # Deep, authoritative
                "en-US-EricNeural",         # Clear, professional
                "en-US-GuyNeural",          # Warm, engaging
            ],
            "professional_female": [
                "en-US-JennyNeural",        # Friendly, clear
                "en-US-AriaNeural",         # Professional, warm
                "en-US-SaraNeural",         # Energetic, clear
            ],
            "energetic_male": [
                "en-US-DavisNeural",        # Energetic, young
                "en-US-TonyNeural",         # Dynamic, engaging
            ],
            "energetic_female": [
                "en-US-MichelleNeural",     # Energetic, enthusiastic
                "en-US-AshleyNeural",       # Lively, engaging
            ]
        }


# Example usage and testing
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    narrator = Narrator()
    
    # Test script
    test_script = """
    Have you heard about the AI repository that's taking GitHub by storm? 
    With over 25,000 stars, AutoGPT is revolutionizing how we think about autonomous AI agents. 
    It's an experimental project that makes GPT-4 fully autonomous, capable of completing tasks without human intervention. 
    This is the future of AI, and it's available right now. 
    Check the link in the description to explore this game-changing technology!
    """
    
    output_file = "test_narration.mp3"
    
    success = narrator.generate_speech(test_script, output_file)
    
    if success:
        print(f"\n✅ Audio generated successfully: {output_file}")
    else:
        print("\n❌ Audio generation failed")
    
    # List recommended voices
    print("\n=== RECOMMENDED VOICES ===")
    voices = narrator.get_recommended_voices()
    for category, voice_list in voices.items():
        print(f"\n{category.replace('_', ' ').title()}:")
        for voice in voice_list:
            print(f"  - {voice}")
