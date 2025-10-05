import os
import logging
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Application configuration class"""
    
    # Azure Configuration
    AZURE_COGNITIVE_SERVICES_ENDPOINT = os.getenv("AZURE_COGNITIVE_SERVICES_ENDPOINT")
    AZURE_COGNITIVE_SERVICES_KEY = os.getenv("AZURE_COGNITIVE_SERVICES_KEY")
    AZURE_STORAGE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
    
    # OpenAI Configuration
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4")
    
    # GitHub Configuration
    GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
    
    # Azure Functions Configuration
    AZURE_WEBJOBS_STORAGE = os.getenv("AzureWebJobsStorage")
    FUNCTIONS_WORKER_RUNTIME = os.getenv("FUNCTIONS_WORKER_RUNTIME", "python")
    
    # Application Configuration
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    MAX_CONCURRENT_REVIEWS = int(os.getenv("MAX_CONCURRENT_REVIEWS", "10"))
    REVIEW_TIMEOUT_SECONDS = int(os.getenv("REVIEW_TIMEOUT_SECONDS", "30"))
    
    @classmethod
    def validate_config(cls) -> bool:
        """Validate that all required configuration is present"""
        required_vars = [
            cls.AZURE_COGNITIVE_SERVICES_ENDPOINT,
            cls.AZURE_COGNITIVE_SERVICES_KEY,
            cls.OPENAI_API_KEY,
            cls.GITHUB_TOKEN
        ]
        
        missing_vars = []
        for i, var in enumerate(required_vars):
            if not var:
                var_names = [
                    "AZURE_COGNITIVE_SERVICES_ENDPOINT",
                    "AZURE_COGNITIVE_SERVICES_KEY", 
                    "OPENAI_API_KEY",
                    "GITHUB_TOKEN"
                ]
                missing_vars.append(var_names[i])
        
        if missing_vars:
            logging.error(f"Missing required environment variables: {', '.join(missing_vars)}")
            return False
        
        return True

# Setup logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
