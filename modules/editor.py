"""
Module 4: The Editor (Video Engine)
Creates YouTube Shorts videos using MoviePy with optimized portrait layout
"""
import logging
from pathlib import Path
from typing import Optional, Tuple
from PIL import Image, ImageFilter, ImageEnhance
from moviepy.editor import (
    ImageClip,
    AudioFileClip,
    CompositeVideoClip,
    TextClip,
)
from config import config

logger = logging.getLogger(__name__)


class VideoEditor:
    """Generates YouTube Shorts videos with professional layouts"""
    
    def __init__(self):
        self.width = config.video_width  # 1080 for 9:16
        self.height = config.video_height  # 1920 for 9:16
        self.fps = config.video_fps
        logger.info(f"VideoEditor initialized: {self.width}x{self.height} @ {self.fps}fps")
    
    def _create_background_layer(
        self,
        image_path: str,
        duration: float
    ) -> ImageClip:
        """
        Create a blurred, darkened background layer
        
        Args:
            image_path: Path to the source image
            duration: Duration in seconds
            
        Returns:
            ImageClip for background
        """
        try:
            # Open and process image
            img = Image.open(image_path)
            
            # Convert to RGB if necessary
            if img.mode != "RGB":
                img = img.convert("RGB")
            
            # Resize to fill screen (zoom in effect)
            img_ratio = img.width / img.height
            target_ratio = self.width / self.height
            
            if img_ratio > target_ratio:
                # Image is wider - fit to height
                new_height = self.height
                new_width = int(new_height * img_ratio)
            else:
                # Image is taller - fit to width
                new_width = self.width
                new_height = int(new_width / img_ratio)
            
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # Center crop
            left = (new_width - self.width) // 2
            top = (new_height - self.height) // 2
            img = img.crop((left, top, left + self.width, top + self.height))
            
            # Apply blur
            img = img.filter(ImageFilter.GaussianBlur(radius=30))
            
            # Darken
            enhancer = ImageEnhance.Brightness(img)
            img = enhancer.enhance(0.3)  # 30% brightness
            
            # Save temporary processed image
            temp_bg_path = Path(config.output_dir) / "temp_background.png"
            img.save(temp_bg_path)
            
            # Create clip
            clip = ImageClip(str(temp_bg_path)).set_duration(duration)
            
            logger.info("Background layer created")
            return clip
            
        except Exception as e:
            logger.error(f"Failed to create background layer: {e}")
            raise
    
    def _create_foreground_layer(
        self,
        image_path: str,
        duration: float
    ) -> ImageClip:
        """
        Create centered foreground layer with the original image
        
        Args:
            image_path: Path to the source image
            duration: Duration in seconds
            
        Returns:
            ImageClip for foreground
        """
        try:
            # Open image
            img = Image.open(image_path)
            
            # Convert to RGB if necessary
            if img.mode != "RGB":
                img = img.convert("RGB")
            
            # Calculate size to fit within screen while maintaining aspect ratio
            # Leave 10% margin on each side
            max_width = int(self.width * 0.8)
            max_height = int(self.height * 0.5)  # Use middle 50% of screen
            
            img_ratio = img.width / img.height
            
            if img.width > max_width or img.height > max_height:
                if img_ratio > (max_width / max_height):
                    # Width is limiting factor
                    new_width = max_width
                    new_height = int(new_width / img_ratio)
                else:
                    # Height is limiting factor
                    new_height = max_height
                    new_width = int(new_height * img_ratio)
                
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # Save temporary processed image
            temp_fg_path = Path(config.output_dir) / "temp_foreground.png"
            img.save(temp_fg_path)
            
            # Create clip and position in center
            clip = (
                ImageClip(str(temp_fg_path))
                .set_duration(duration)
                .set_position("center")
            )
            
            logger.info("Foreground layer created")
            return clip
            
        except Exception as e:
            logger.error(f"Failed to create foreground layer: {e}")
            raise
    
    def _create_text_overlay(
        self,
        text: str,
        duration: float,
        position: Tuple[str, str] = ("center", 100)
    ) -> Optional[TextClip]:
        """
        Create text overlay (optional, requires ImageMagick)
        
        Args:
            text: Text to display
            duration: Duration in seconds
            position: (horizontal, vertical) position
            
        Returns:
            TextClip or None if ImageMagick not available
        """
        try:
            clip = (
                TextClip(
                    text,
                    fontsize=70,
                    color="white",
                    font="Arial-Bold",
                    stroke_color="black",
                    stroke_width=2,
                    method="caption",
                    size=(self.width - 200, None),
                )
                .set_duration(duration)
                .set_position(position)
            )
            
            logger.info("Text overlay created")
            return clip
            
        except Exception as e:
            logger.warning(f"Text overlay creation failed (ImageMagick may not be installed): {e}")
            return None
    
    def create_video(
        self,
        image_path: str,
        audio_path: str,
        output_path: str,
        title: Optional[str] = None
    ) -> bool:
        """
        Create the final video combining all layers
        
        Args:
            image_path: Path to the repository OpenGraph image
            audio_path: Path to the narration MP3
            output_path: Path to save the final video
            title: Optional repository name for text overlay
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info("Starting video creation")
            
            # Load audio to get duration
            audio = AudioFileClip(audio_path)
            duration = audio.duration
            
            logger.info(f"Audio duration: {duration:.2f} seconds")
            
            # Create layers
            background = self._create_background_layer(image_path, duration)
            foreground = self._create_foreground_layer(image_path, duration)
            
            # Composite layers
            layers = [background, foreground]
            
            # Add text overlay if title provided
            if title:
                text_overlay = self._create_text_overlay(title, duration)
                if text_overlay:
                    layers.append(text_overlay)
            
            # Create composite video
            video = CompositeVideoClip(layers, size=(self.width, self.height))
            
            # Add audio
            video = video.set_audio(audio)
            
            # Write final video
            logger.info(f"Writing video to {output_path}")
            video.write_videofile(
                output_path,
                fps=self.fps,
                codec="libx264",
                audio_codec="aac",
                preset="medium",
                threads=4,
                logger=None,  # Suppress MoviePy's verbose output
            )
            
            # Cleanup
            video.close()
            audio.close()
            
            # Remove temporary files
            temp_bg = Path(config.output_dir) / "temp_background.png"
            temp_fg = Path(config.output_dir) / "temp_foreground.png"
            temp_bg.unlink(missing_ok=True)
            temp_fg.unlink(missing_ok=True)
            
            logger.info("Video created successfully")
            return True
            
        except Exception as e:
            logger.error(f"Video creation failed: {e}")
            return False


# Example usage and testing
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Note: This requires test_image.png and test_narration.mp3 to exist
    editor = VideoEditor()
    
    success = editor.create_video(
        image_path="test_image.png",
        audio_path="test_narration.mp3",
        output_path="test_video.mp4",
        title="AutoGPT"
    )
    
    if success:
        print("\n✅ Video created successfully: test_video.mp4")
    else:
        print("\n❌ Video creation failed")
