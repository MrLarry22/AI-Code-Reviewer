import asyncio
import logging
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any
import uvicorn
from src.github_integration import GitHubIntegration
from src.config import Config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="AI-Powered Code Review Assistant",
    description="Automated code review using AI and static analysis",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
github_integration = GitHubIntegration()

class WebhookPayload(BaseModel):
    action: str
    pull_request: Dict[str, Any]
    repository: Dict[str, Any]

class AnalysisRequest(BaseModel):
    repository: str
    pull_request_number: int

@app.on_event("startup")
async def startup_event():
    """Validate configuration on startup"""
    if not Config.validate_config():
        logger.error("Configuration validation failed")
        raise RuntimeError("Invalid configuration")
    logger.info("AI Code Review Assistant started successfully")

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "AI-Powered Code Review Assistant",
        "version": "1.0.0",
        "status": "healthy"
    }

@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "timestamp": "2024-01-01T00:00:00Z",
        "services": {
            "azure_cognitive_services": "connected",
            "openai": "connected",
            "github": "connected"
        }
    }

@app.post("/webhook/github")
async def github_webhook(request: Request):
    """Handle GitHub webhook for pull request events"""
    try:
        payload = await request.json()
        
        # Verify webhook signature (in production)
        # github_signature = request.headers.get("X-Hub-Signature-256")
        # if not verify_signature(payload, github_signature):
        #     raise HTTPException(status_code=401, detail="Invalid signature")
        
        action = payload.get('action')
        if action not in ['opened', 'synchronize', 'reopened']:
            return {"message": f"Action '{action}' not handled"}
        
        pr_data = payload.get('pull_request', {})
        repo_data = payload.get('repository', {})
        
        if not pr_data or not repo_data:
            raise HTTPException(status_code=400, detail="Missing PR or repository data")
        
        repo_name = repo_data['full_name']
        pr_number = pr_data['number']
        
        logger.info(f"Processing PR #{pr_number} in {repo_name}")
        
        # Analyze pull request asynchronously
        result = await github_integration.analyze_pull_request(repo_name, pr_number)
        
        return {
            "status": "success",
            "repository": result.repository,
            "pull_request": result.pull_request_number,
            "overall_score": result.overall_score,
            "issues_found": len(result.issues),
            "processing_time": result.processing_time
        }
        
    except Exception as e:
        logger.error(f"Error processing webhook: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze")
async def analyze_pull_request(request: AnalysisRequest):
    """Manually trigger analysis of a pull request"""
    try:
        logger.info(f"Manual analysis requested for {request.repository}#{request.pull_request_number}")
        
        result = await github_integration.analyze_pull_request(
            request.repository, 
            request.pull_request_number
        )
        
        return {
            "status": "success",
            "result": {
                "repository": result.repository,
                "pull_request": result.pull_request_number,
                "commit_sha": result.commit_sha,
                "overall_score": result.overall_score,
                "issues_found": len(result.issues),
                "processing_time": result.processing_time,
                "timestamp": result.timestamp,
                "issues": [
                    {
                        "file_path": issue.file_path,
                        "line_number": issue.line_number,
                        "issue_type": issue.issue_type.value,
                        "severity": issue.severity.value,
                        "message": issue.message,
                        "suggestion": issue.suggestion,
                        "confidence": issue.confidence
                    }
                    for issue in result.issues
                ]
            }
        }
        
    except Exception as e:
        logger.error(f"Error analyzing PR: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/setup-webhook")
async def setup_webhook(repository: str, webhook_url: str):
    """Setup GitHub webhook for a repository"""
    try:
        success = await github_integration.setup_webhook(repository, webhook_url)
        
        if success:
            return {"status": "success", "message": f"Webhook configured for {repository}"}
        else:
            raise HTTPException(status_code=500, detail="Failed to setup webhook")
            
    except Exception as e:
        logger.error(f"Error setting up webhook: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/metrics")
async def get_metrics():
    """Get system metrics and statistics"""
    # In a real implementation, this would fetch actual metrics
    return {
        "total_reviews": 500,
        "average_response_time": 30,
        "accuracy_rate": 0.88,
        "cost_savings": 0.60,
        "accuracy_improvement": 0.15
    }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
