"""
Module 5: The Publisher (YouTube API)
Uploads videos to YouTube using the YouTube Data API v3

SETUP INSTRUCTIONS:
1. Go to https://console.cloud.google.com/
2. Create a new project or select existing
3. Enable "YouTube Data API v3"
4. Go to Credentials → Create Credentials → OAuth 2.0 Client ID
5. Application type: Desktop app
6. Download the JSON file and save as client_secret.json
7. First run will open browser for authentication
"""
import logging
import pickle
from pathlib import Path
from typing import Optional, Dict
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError
from config import config

logger = logging.getLogger(__name__)


class YouTubePublisher:
    """Handles authentication and uploading to YouTube"""
    
    def __init__(self):
        self.credentials = None
        self.youtube = None
        self._authenticate()
    
    def _authenticate(self):
        """
        Authenticate with YouTube API using OAuth 2.0
        
        On first run, opens browser for user authorization.
        Subsequent runs use saved credentials from token.json
        """
        creds = None
        
        # Check if we have saved credentials
        if config.token_path.exists():
            try:
                with open(config.token_path, "rb") as token:
                    creds = pickle.load(token)
                logger.info("Loaded saved credentials")
            except Exception as e:
                logger.warning(f"Failed to load saved credentials: {e}")
        
        # If credentials are invalid or don't exist, get new ones
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    logger.info("Refreshing expired credentials")
                    creds.refresh(Request())
                except Exception as e:
                    logger.error(f"Failed to refresh credentials: {e}")
                    creds = None
            
            if not creds:
                if not config.client_secret_path.exists():
                    raise FileNotFoundError(
                        f"client_secret.json not found at {config.client_secret_path}\n"
                        "Please follow setup instructions in the module docstring."
                    )
                
                logger.info("Starting OAuth flow (browser will open)")
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(config.client_secret_path),
                    config.youtube_scopes
                )
                creds = flow.run_local_server(port=0)
                logger.info("OAuth flow completed successfully")
            
            # Save credentials for next run
            with open(config.token_path, "wb") as token:
                pickle.dump(creds, token)
            logger.info(f"Credentials saved to {config.token_path}")
        
        self.credentials = creds
        
        # Build YouTube API client
        self.youtube = build(
            config.youtube_api_service_name,
            config.youtube_api_version,
            credentials=creds
        )
        logger.info("YouTube API client initialized")
    
    def upload_video(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: Optional[list] = None,
        category_id: str = "28",  # Science & Technology
        privacy_status: Optional[str] = None
    ) -> Optional[Dict]:
        """
        Upload a video to YouTube
        
        Args:
            video_path: Path to the video file
            title: Video title (max 100 characters)
            description: Video description (max 5000 characters)
            tags: List of tags/keywords
            category_id: YouTube category ID (default: 28 = Science & Technology)
            privacy_status: 'private', 'public', or 'unlisted'
            
        Returns:
            Dict with video info if successful, None otherwise
            {
                'video_id': str,
                'url': str,
                'title': str,
                'privacy_status': str
            }
        """
        if not Path(video_path).exists():
            logger.error(f"Video file not found: {video_path}")
            return None
        
        privacy = privacy_status or config.video_privacy_status
        
        # Prepare video metadata
        body = {
            "snippet": {
                "title": title[:100],  # YouTube limit
                "description": description[:5000],  # YouTube limit
                "tags": tags or ["AI", "GitHub", "Programming", "Technology"],
                "categoryId": category_id,
            },
            "status": {
                "privacyStatus": privacy,
                "selfDeclaredMadeForKids": False,
            }
        }
        
        # Add #Shorts to title if not present (helps YouTube recognize it as a Short)
        if "#Shorts" not in body["snippet"]["title"]:
            body["snippet"]["title"] += " #Shorts"
        
        # Prepare video file for upload
        media = MediaFileUpload(
            video_path,
            mimetype="video/mp4",
            resumable=True,
            chunksize=1024 * 1024  # 1MB chunks
        )
        
        try:
            logger.info(f"Uploading video: {title}")
            
            # Execute upload
            request = self.youtube.videos().insert(
                part=",".join(body.keys()),
                body=body,
                media_body=media
            )
            
            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    progress = int(status.progress() * 100)
                    logger.info(f"Upload progress: {progress}%")
            
            video_id = response["id"]
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            
            result = {
                "video_id": video_id,
                "url": video_url,
                "title": response["snippet"]["title"],
                "privacy_status": response["status"]["privacyStatus"]
            }
            
            logger.info(f"Video uploaded successfully: {video_url}")
            return result
            
        except HttpError as e:
            logger.error(f"YouTube API error: {e}")
            return None
        except Exception as e:
            logger.error(f"Upload failed: {e}")
            return None
    
    def update_video_privacy(self, video_id: str, privacy_status: str) -> bool:
        """
        Update the privacy status of an existing video
        
        Args:
            video_id: YouTube video ID
            privacy_status: 'private', 'public', or 'unlisted'
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Updating video {video_id} privacy to {privacy_status}")
            
            self.youtube.videos().update(
                part="status",
                body={
                    "id": video_id,
                    "status": {
                        "privacyStatus": privacy_status
                    }
                }
            ).execute()
            
            logger.info("Privacy status updated successfully")
            return True
            
        except HttpError as e:
            logger.error(f"Failed to update privacy: {e}")
            return False


# Example usage and testing
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Note: This requires client_secret.json to be set up
    try:
        publisher = YouTubePublisher()
        
        # Test upload (requires test_video.mp4 to exist)
        result = publisher.upload_video(
            video_path="test_video.mp4",
            title="🤖 This AI Repository is MIND-BLOWING!",
            description="""AutoGPT is revolutionizing autonomous AI agents!

⭐ 25,000+ GitHub Stars
🔗 Check it out: https://github.com/Significant-Gravitas/AutoGPT

#AI #GitHub #Programming #AutoGPT #MachineLearning #Shorts""",
            tags=["AI", "AutoGPT", "GitHub", "Programming", "Machine Learning"],
            privacy_status="private"
        )
        
        if result:
            print(f"\n✅ Video uploaded successfully!")
            print(f"Video ID: {result['video_id']}")
            print(f"URL: {result['url']}")
            print(f"Privacy: {result['privacy_status']}")
        else:
            print("\n❌ Upload failed")
            
    except FileNotFoundError as e:
        print(f"\n❌ Setup Error: {e}")
        print("\nPlease follow the setup instructions in the module docstring.")
