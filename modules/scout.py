"""
Module 1: The Scout (GitHub Scanner)
Discovers trending AI repositories using GitHub Search API
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, List
import requests
from tenacity import retry, stop_after_attempt, wait_exponential
from config import config

logger = logging.getLogger(__name__)


class GitHubScout:
    """Scans GitHub for trending AI repositories"""
    
    def __init__(self):
        self.api_url = config.github_api_url
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
        }
        
        # Add authentication if token provided
        if config.github_token:
            self.headers["Authorization"] = f"token {config.github_token}"
            logger.info("GitHub authentication configured")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        reraise=True
    )
    def find_trending_repo(self) -> Optional[Dict]:
        """
        Find a trending AI repository from the last N days
        
        Returns:
            Dict with repo data: {
                'name': str,
                'full_name': str,
                'description': str,
                'html_url': str,
                'stars': int,
                'language': str,
                'topics': List[str],
                'opengraph_image_url': str
            }
        """
        # Calculate date range
        lookback_date = datetime.now() - timedelta(days=config.github_lookback_days)
        date_str = lookback_date.strftime("%Y-%m-%d")
        
        # Build search query for AI/Agent repositories
        # Example: topic:ai OR topic:agent created:>2024-10-21 stars:>100
        topics_query = " OR ".join([f"topic:{topic}" for topic in config.github_topics])
        query = f"({topics_query}) created:>{date_str} stars:>{config.github_min_stars}"
        
        params = {
            "q": query,
            "sort": "stars",
            "order": "desc",
            "per_page": 10  # Get top 10 to have variety
        }
        
        try:
            logger.info(f"Searching GitHub with query: {query}")
            response = requests.get(
                self.api_url,
                headers=self.headers,
                params=params,
                timeout=10
            )
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("total_count", 0) == 0:
                logger.warning("No repositories found matching criteria")
                return None
            
            # Get the first repository (highest stars)
            repo = data["items"][0]
            
            # Extract relevant information
            repo_data = {
                "name": repo["name"],
                "full_name": repo["full_name"],
                "description": repo.get("description", "No description available"),
                "html_url": repo["html_url"],
                "stars": repo["stargazers_count"],
                "language": repo.get("language", "Unknown"),
                "topics": repo.get("topics", []),
                "owner": repo["owner"]["login"],
                "created_at": repo["created_at"],
            }
            
            # Generate OpenGraph image URL
            # Format: https://opengraph.githubassets.com/1/{owner}/{repo}
            repo_data["opengraph_image_url"] = (
                f"https://opengraph.githubassets.com/1/"
                f"{repo_data['owner']}/{repo_data['name']}"
            )
            
            logger.info(f"Found trending repo: {repo_data['full_name']} ({repo_data['stars']} stars)")
            return repo_data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"GitHub API request failed: {e}")
            raise
        except (KeyError, IndexError) as e:
            logger.error(f"Failed to parse GitHub response: {e}")
            raise
    
    def download_opengraph_image(self, image_url: str, save_path: str) -> bool:
        """
        Download the OpenGraph image for the repository
        
        Args:
            image_url: URL of the OpenGraph image
            save_path: Local path to save the image
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Downloading OpenGraph image from {image_url}")
            response = requests.get(image_url, timeout=15)
            response.raise_for_status()
            
            with open(save_path, "wb") as f:
                f.write(response.content)
            
            logger.info(f"Image saved to {save_path}")
            return True
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to download image: {e}")
            return False


# Example usage and testing
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    scout = GitHubScout()
    repo = scout.find_trending_repo()
    
    if repo:
        print(f"\nFound Repository:")
        print(f"Name: {repo['full_name']}")
        print(f"Stars: {repo['stars']}")
        print(f"Description: {repo['description']}")
        print(f"URL: {repo['html_url']}")
        print(f"Image: {repo['opengraph_image_url']}")
        
        # Test image download
        scout.download_opengraph_image(
            repo['opengraph_image_url'],
            "test_image.png"
        )
