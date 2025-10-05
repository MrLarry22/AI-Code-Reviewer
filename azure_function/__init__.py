import azure.functions as func
import json
import logging
import asyncio
from src.github_integration import GitHubIntegration
from src.config import Config

# Initialize components
github_integration = GitHubIntegration()
logger = logging.getLogger(__name__)

async def main(req: func.HttpRequest) -> func.HttpResponse:
    """Azure Function entry point for GitHub webhook"""
    try:
        # Validate configuration
        if not Config.validate_config():
            return func.HttpResponse(
                "Configuration validation failed",
                status_code=500
            )
        
        # Parse GitHub webhook payload
        try:
            webhook_data = req.get_json()
        except ValueError:
            return func.HttpResponse(
                "Invalid JSON payload",
                status_code=400
            )
        
        if not webhook_data:
            return func.HttpResponse(
                "Empty payload",
                status_code=400
            )
        
        # Handle pull request events
        if webhook_data.get('action') in ['opened', 'synchronize', 'reopened']:
            pr_data = webhook_data.get('pull_request', {})
            repo_data = webhook_data.get('repository', {})
            
            if not pr_data or not repo_data:
                return func.HttpResponse(
                    "Missing pull request or repository data",
                    status_code=400
                )
            
            repo_name = repo_data['full_name']
            pr_number = pr_data['number']
            
            logger.info(f"Processing PR #{pr_number} in {repo_name}")
            
            # Analyze pull request
            try:
                result = await github_integration.analyze_pull_request(repo_name, pr_number)
                
                response_data = {
                    'status': 'success',
                    'repository': result.repository,
                    'pull_request': result.pull_request_number,
                    'overall_score': result.overall_score,
                    'issues_found': len(result.issues),
                    'processing_time': result.processing_time
                }
                
                return func.HttpResponse(
                    json.dumps(response_data),
                    status_code=200,
                    mimetype="application/json"
                )
                
            except Exception as e:
                logger.error(f"Error analyzing PR {repo_name}#{pr_number}: {e}")
                return func.HttpResponse(
                    f"Error analyzing pull request: {str(e)}",
                    status_code=500
                )
        
        # Handle other webhook events
        else:
            return func.HttpResponse(
                f"Webhook event '{webhook_data.get('action')}' not handled",
                status_code=200
            )
    
    except Exception as e:
        logger.error(f"Unexpected error in Azure Function: {e}")
        return func.HttpResponse(
            f"Internal server error: {str(e)}",
            status_code=500
        )
