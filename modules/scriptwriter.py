"""
Module 2: The Scriptwriter (LLM Integration)
Generates engaging 40-second scripts using Google Gemini API
"""
import logging
import json
from typing import Dict, Optional
import google.generativeai as genai
from tenacity import retry, stop_after_attempt, wait_exponential
from config import config

logger = logging.getLogger(__name__)


class ScriptWriter:
    """Generates viral-style scripts for YouTube Shorts using LLM"""
    
    def __init__(self):
        if not config.gemini_api_key:
            raise ValueError("GEMINI_API_KEY not configured")
        
        genai.configure(api_key=config.gemini_api_key)
        
        # Use Gemini 1.5 Flash for fast, cost-effective generation
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        logger.info("Gemini API configured successfully")
    
    def _build_prompt(self, repo_data: Dict) -> str:
        """
        Build an optimized prompt for generating Short-form video scripts
        
        Args:
            repo_data: Repository information from GitHubScout
            
        Returns:
            Formatted prompt string
        """
        prompt = f"""You are an expert YouTube Shorts scriptwriter specializing in tech content. 
Your scripts are high-energy, engaging, and designed to go viral.

REPOSITORY INFORMATION:
- Name: {repo_data['name']}
- Description: {repo_data['description']}
- Stars: {repo_data['stars']}
- Language: {repo_data['language']}
- Topics: {', '.join(repo_data.get('topics', []))}
- URL: {repo_data['html_url']}

TASK:
Create a 40-second YouTube Short script about this trending AI repository.

SCRIPT STRUCTURE (MANDATORY):
1. HOOK (0-5 seconds): Start with a jaw-dropping statement or question
2. PROBLEM (5-15 seconds): What problem does this solve? Why should viewers care?
3. SOLUTION (15-35 seconds): Explain the repository and its key features
4. CTA (35-40 seconds): Strong call-to-action - check link in description

STYLE REQUIREMENTS:
- High-energy, conversational tone
- Short, punchy sentences
- Use power words (revolutionary, game-changing, incredible)
- Create urgency and FOMO
- Optimize for spoken word (max 40 seconds when read aloud)
- No markdown, just plain text for speech

OUTPUT FORMAT (MUST BE VALID JSON):
{{
  "title": "Catchy YouTube title with emoji (max 60 chars)",
  "description": "SEO-optimized description with relevant hashtags and link to {repo_data['html_url']}",
  "script_content": "The actual script to be narrated (conversational, 40 seconds max)"
}}

CRITICAL: Return ONLY valid JSON. No markdown code blocks, no extra text."""

        return prompt
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        reraise=True
    )
    def generate_script(self, repo_data: Dict) -> Optional[Dict]:
        """
        Generate a script for the repository
        
        Args:
            repo_data: Repository information
            
        Returns:
            Dict with keys: title, description, script_content
        """
        try:
            prompt = self._build_prompt(repo_data)
            logger.info(f"Generating script for {repo_data['full_name']}")
            
            # Generate content
            response = self.model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.9,  # High creativity for viral content
                    top_p=0.95,
                    top_k=40,
                    max_output_tokens=1024,
                )
            )
            
            # Extract and parse JSON response
            raw_text = response.text.strip()
            
            # Clean up potential markdown code blocks
            if raw_text.startswith("```
                raw_text = raw_text.split("```json")[1]
            if raw_text.startswith("```
                raw_text = raw_text.split("```")[1]
            if raw_text.endswith("```
                raw_text = raw_text.rsplit("```", 1)[0]
            
            raw_text = raw_text.strip()
            
            # Parse JSON
            script_data = json.loads(raw_text)
            
            # Validate required fields
            required_fields = ["title", "description", "script_content"]
            if not all(field in script_data for field in required_fields):
                raise ValueError(f"Missing required fields in script: {required_fields}")
            
            logger.info(f"Script generated successfully: {script_data['title']}")
            return script_data
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}\nRaw response: {raw_text}")
            raise
        except Exception as e:
            logger.error(f"Script generation failed: {e}")
            raise
    
    def estimate_duration(self, text: str, words_per_minute: int = 150) -> float:
        """
        Estimate the duration of spoken text
        
        Args:
            text: The text to estimate
            words_per_minute: Average speaking rate (default 150 WPM)
            
        Returns:
            Estimated duration in seconds
        """
        word_count = len(text.split())
        duration = (word_count / words_per_minute) * 60
        return duration


# Example usage and testing
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Mock repository data for testing
    mock_repo = {
        "name": "AutoGPT",
        "full_name": "Significant-Gravitas/AutoGPT",
        "description": "An experimental open-source attempt to make GPT-4 fully autonomous.",
        "html_url": "https://github.com/Significant-Gravitas/AutoGPT",
        "stars": 25000,
        "language": "Python",
        "topics": ["ai", "gpt-4", "autonomous-agents"],
        "owner": "Significant-Gravitas"
    }
    
    writer = ScriptWriter()
    script = writer.generate_script(mock_repo)
    
    if script:
        print("\n=== GENERATED SCRIPT ===")
        print(f"Title: {script['title']}")
        print(f"\nDescription: {script['description']}")
        print(f"\nScript:\n{script['script_content']}")
        print(f"\nEstimated duration: {writer.estimate_duration(script['script_content']):.1f} seconds")
