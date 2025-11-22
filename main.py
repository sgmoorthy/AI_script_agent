"""
YouTube Shorts AI Automation - Main Orchestrator

This is the main entry point that coordinates all modules to:
1. Find trending AI repositories on GitHub
2. Generate viral scripts using LLM
3. Convert scripts to speech
4. Create professional videos
5. Upload to YouTube
6. Run on a daily schedule

Usage:
    python main.py              # Run once immediately
    python main.py --schedule   # Run on daily schedule
    python main.py --test       # Test mode (no upload)
"""
import sys
import logging
import argparse
from datetime import datetime
from pathlib import Path
import schedule
import time

from config import config
from modules import (
    GitHubScout,
    ScriptWriter,
    Narrator,
    VideoEditor,
    YouTubePublisher,
)

# Configure logging
log_file = config.log_dir / f"youtube_shorts_{datetime.now().strftime('%Y%m%d')}.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class YouTubeShortsAutomation:
    """Main orchestrator for the YouTube Shorts automation pipeline"""
    
    def __init__(self, test_mode: bool = False):
        """
        Initialize the automation pipeline
        
        Args:
            test_mode: If True, skip YouTube upload
        """
        self.test_mode = test_mode
        
        # Initialize modules
        try:
            logger.info("Initializing modules...")
            self.scout = GitHubScout()
            self.writer = ScriptWriter()
            self.narrator = Narrator()
            self.editor = VideoEditor()
            
            if not test_mode:
                self.publisher = YouTubePublisher()
            else:
                self.publisher = None
                logger.info("Test mode: YouTube upload disabled")
            
            logger.info("All modules initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize modules: {e}")
            raise
    
    def generate_short(self) -> bool:
        """
        Execute the complete pipeline to generate and publish a Short
        
        Returns:
            True if successful, False otherwise
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        try:
            logger.info("=" * 80)
            logger.info(f"Starting YouTube Shorts generation pipeline - {timestamp}")
            logger.info("=" * 80)
            
            # Step 1: Scout for trending repository
            logger.info("\n📡 STEP 1: Scouting for trending AI repository...")
            repo_data = self.scout.find_trending_repo()
            
            if not repo_data:
                logger.error("No trending repositories found")
                return False
            
            logger.info(f"✅ Found: {repo_data['full_name']} ({repo_data['stars']} ⭐)")
            
            # Download repository image
            image_filename = f"repo_image_{timestamp}.png"
            image_path = config.output_dir / image_filename
            
            if not self.scout.download_opengraph_image(
                repo_data["opengraph_image_url"],
                str(image_path)
            ):
                logger.error("Failed to download repository image")
                return False
            
            # Step 2: Generate script
            logger.info("\n✍️  STEP 2: Generating viral script...")
            script_data = self.writer.generate_script(repo_data)
            
            if not script_data:
                logger.error("Script generation failed")
                return False
            
            logger.info(f"✅ Script: {script_data['title']}")
            estimated_duration = self.writer.estimate_duration(script_data['script_content'])
            logger.info(f"   Estimated duration: {estimated_duration:.1f} seconds")
            
            # Step 3: Generate narration
            logger.info("\n🎙️  STEP 3: Generating narration...")
            audio_filename = f"narration_{timestamp}.mp3"
            audio_path = config.output_dir / audio_filename
            
            if not self.narrator.generate_speech(
                script_data["script_content"],
                str(audio_path)
            ):
                logger.error("Narration generation failed")
                return False
            
            logger.info(f"✅ Audio saved: {audio_filename}")
            
            # Step 4: Create video
            logger.info("\n🎬 STEP 4: Creating video...")
            video_filename = f"short_{timestamp}.mp4"
            video_path = config.output_dir / video_filename
            
            if not self.editor.create_video(
                image_path=str(image_path),
                audio_path=str(audio_path),
                output_path=str(video_path),
                title=repo_data["name"]
            ):
                logger.error("Video creation failed")
                return False
            
            logger.info(f"✅ Video saved: {video_filename}")
            
            # Step 5: Upload to YouTube
            if not self.test_mode:
                logger.info("\n📤 STEP 5: Uploading to YouTube...")
                
                result = self.publisher.upload_video(
                    video_path=str(video_path),
                    title=script_data["title"],
                    description=script_data["description"],
                    tags=["AI", "GitHub", "Technology"] + repo_data.get("topics", [])[:5],
                    category_id="28",  # Science & Technology
                )
                
                if result:
                    logger.info(f"✅ Video uploaded successfully!")
                    logger.info(f"   URL: {result['url']}")
                    logger.info(f"   Privacy: {result['privacy_status']}")
                else:
                    logger.error("Upload to YouTube failed")
                    return False
            else:
                logger.info("\n📤 STEP 5: Skipped (test mode)")
            
            # Success summary
            logger.info("\n" + "=" * 80)
            logger.info("🎉 PIPELINE COMPLETED SUCCESSFULLY!")
            logger.info("=" * 80)
            logger.info(f"Repository: {repo_data['full_name']}")
            logger.info(f"Title: {script_data['title']}")
            logger.info(f"Video: {video_path}")
            
            if not self.test_mode and result:
                logger.info(f"YouTube: {result['url']}")
            
            logger.info("=" * 80)
            
            return True
            
        except Exception as e:
            logger.error(f"Pipeline failed: {e}", exc_info=True)
            return False
    
    def run_scheduled(self):
        """Run the pipeline on a daily schedule"""
        schedule_time = config.schedule_time
        
        logger.info(f"🕐 Scheduling daily run at {schedule_time}")
        schedule.every().day.at(schedule_time).do(self.generate_short)
        
        # Also run once immediately
        logger.info("▶️  Running initial generation...")
        self.generate_short()
        
        # Keep running on schedule
        logger.info(f"⏰ Waiting for scheduled time: {schedule_time}")
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute


def main():
    """Main entry point with CLI argument parsing"""
    parser = argparse.ArgumentParser(
        description="YouTube Shorts AI Automation - Generate viral content about trending AI repos"
    )
    parser.add_argument(
        "--schedule",
        action="store_true",
        help="Run on daily schedule (default: run once and exit)"
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Test mode: skip YouTube upload"
    )
    parser.add_argument(
        "--validate-config",
        action="store_true",
        help="Validate configuration and exit"
    )
    
    args = parser.parse_args()
    
    # Validate configuration
    if args.validate_config or not any([args.schedule, args.test]):
        errors = config.validate_config()
        if errors:
            print("❌ Configuration errors found:")
            for error in errors:
                print(f"  - {error}")
            print("\nPlease check your .env file and ensure all required values are set.")
            sys.exit(1)
        else:
            print("✅ Configuration is valid!")
            if args.validate_config:
                sys.exit(0)
    
    try:
        # Initialize automation
        automation = YouTubeShortsAutomation(test_mode=args.test)
        
        if args.schedule:
            # Run on schedule
            automation.run_scheduled()
        else:
            # Run once
            success = automation.generate_short()
            sys.exit(0 if success else 1)
            
    except KeyboardInterrupt:
        logger.info("\n⏹️  Interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
