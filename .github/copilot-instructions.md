<!-- Use this file to provide workspace-specific custom instructions to Copilot. For more details, visit https://code.visualstudio.com/docs/copilot/copilot-customization#_use-a-githubcopilotinstructionsmd-file -->

# AI-Powered Code Review Assistant - Copilot Instructions

## Project Overview
This is an AI-powered code review assistant that uses Azure Cognitive Services, OpenAI API, and GitHub API to automatically analyze pull requests and provide intelligent feedback on code quality, security, and best practices.

## Key Technologies
- Python 3.9+ with FastAPI and Azure Functions
- Azure Cognitive Services for text analytics
- OpenAI GPT-4 for advanced code analysis
- GitHub API for pull request integration
- Docker for containerization

## Code Style Guidelines
- Follow PEP 8 for Python code formatting
- Use type hints for all function parameters and return values
- Implement comprehensive error handling with logging
- Write docstrings for all classes and methods
- Use async/await for all I/O operations
- Prefer composition over inheritance
- Keep functions focused and under 20 lines when possible

## Architecture Patterns
- Use dependency injection for external services
- Implement the repository pattern for data access
- Use factory pattern for creating analyzer instances
- Apply the strategy pattern for different analysis types
- Follow SOLID principles throughout the codebase

## Security Best Practices
- Never hardcode API keys or sensitive data
- Use environment variables for all configuration
- Implement proper input validation and sanitization
- Use secure communication protocols (HTTPS)
- Implement rate limiting for API endpoints
- Validate webhook signatures from GitHub

## Testing Guidelines
- Write unit tests for all business logic
- Use pytest for testing framework
- Mock external API calls in tests
- Aim for 80%+ code coverage
- Include integration tests for critical workflows
- Test error handling and edge cases

## Performance Considerations
- Use async/await for all I/O operations
- Implement connection pooling for external APIs
- Cache frequently accessed data
- Use batch processing for multiple file analysis
- Implement timeout handling for long-running operations
- Monitor and log performance metrics

## Project Structure
- `src/` - Main application code
- `src/analyzers/` - Code analysis implementations
- `azure_function/` - Azure Functions serverless code
- `tests/` - Test suites
- `main.py` - FastAPI application entry point
- `cli.py` - Command-line interface
- `requirements.txt` - Python dependencies

## Development Workflow
1. Always validate configuration on startup
2. Use structured logging with appropriate levels
3. Implement graceful error handling and recovery
4. Follow the existing code patterns and conventions
5. Update tests when adding new functionality
6. Document any new configuration options
