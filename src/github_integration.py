import asyncio
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from github import Github
import requests
from src.config import Config
from src.models import GitHubPullRequest, CodeReviewResult, CodeIssue
from src.analyzers.ai_analyzer import AICodeAnalyzer
from src.analyzers.static_analyzer import StaticCodeAnalyzer

logger = logging.getLogger(__name__)

class GitHubIntegration:
    """GitHub API integration for pull request analysis"""
    
    def __init__(self):
        self.github = Github(Config.GITHUB_TOKEN)
        self.ai_analyzer = AICodeAnalyzer()
        self.static_analyzer = StaticCodeAnalyzer()
    
    async def analyze_pull_request(self, repo_name: str, pr_number: int) -> CodeReviewResult:
        """Analyze a GitHub pull request and provide feedback"""
        try:
            start_time = datetime.now()
            
            # Get PR details
            repo = self.github.get_repo(repo_name)
            pr = repo.get_pull(pr_number)
            
            # Extract PR information
            github_pr = GitHubPullRequest(
                number=pr_number,
                title=pr.title,
                body=pr.body or "",
                head_sha=pr.head.sha,
                base_sha=pr.base.sha,
                changed_files=[f.filename for f in pr.get_files()],
                additions=pr.additions,
                deletions=pr.deletions,
                repository_name=repo_name,
                author=pr.user.login
            )
            
            # Analyze changed files
            all_issues = []
            for file in pr.get_files():
                if file.patch:  # Only analyze files with changes
                    issues = await self._analyze_file_changes(file, repo_name)
                    all_issues.extend(issues)
            
            # Calculate overall score
            overall_score = self._calculate_overall_score(all_issues)
            
            # Create review result
            processing_time = (datetime.now() - start_time).total_seconds()
            result = CodeReviewResult(
                repository=repo_name,
                pull_request_number=pr_number,
                commit_sha=pr.head.sha,
                issues=all_issues,
                overall_score=overall_score,
                processing_time=processing_time,
                timestamp=datetime.now().isoformat(),
                reviewer_version="1.0.0"
            )
            
            # Post review comments
            await self._post_review_comments(repo, pr, result)
            
            return result
            
        except Exception as e:
            logger.error(f"Error analyzing pull request {repo_name}#{pr_number}: {e}")
            raise
    
    async def _analyze_file_changes(self, file, repo_name: str) -> List[CodeIssue]:
        """Analyze changes in a specific file"""
        try:
            # Get file content
            file_content = self._get_file_content(file)
            if not file_content:
                return []
            
            # Determine file language
            language = self._detect_language(file.filename)
            
            # Run both AI and static analysis
            ai_issues_task = self.ai_analyzer.analyze_code_quality(
                file_content, file.filename, language
            )
            static_issues_task = asyncio.create_task(
                asyncio.to_thread(
                    self.static_analyzer.analyze_code, 
                    file_content, file.filename, language
                )
            )
            
            ai_issues, static_issues = await asyncio.gather(
                ai_issues_task, static_issues_task, return_exceptions=True
            )
            
            # Combine results
            all_issues = []
            if isinstance(ai_issues, list):
                all_issues.extend(ai_issues)
            if isinstance(static_issues, list):
                all_issues.extend(static_issues)
            
            # Filter issues to only include lines that were changed
            changed_lines = self._get_changed_lines(file.patch)
            filtered_issues = [
                issue for issue in all_issues 
                if issue.line_number in changed_lines
            ]
            
            return filtered_issues
            
        except Exception as e:
            logger.error(f"Error analyzing file {file.filename}: {e}")
            return []
    
    def _get_file_content(self, file) -> Optional[str]:
        """Get the content of a file from GitHub"""
        try:
            if hasattr(file, 'contents_url'):
                response = requests.get(
                    file.contents_url,
                    headers={"Authorization": f"token {Config.GITHUB_TOKEN}"}
                )
                if response.status_code == 200:
                    import base64
                    content = base64.b64decode(response.json()['content']).decode('utf-8')
                    return content
            return None
        except Exception as e:
            logger.error(f"Error getting file content: {e}")
            return None
    
    def _detect_language(self, filename: str) -> str:
        """Detect programming language from filename"""
        extension_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.java': 'java',
            '.cs': 'csharp',
            '.cpp': 'cpp',
            '.c': 'c',
            '.go': 'go',
            '.rs': 'rust',
            '.php': 'php',
            '.rb': 'ruby',
            '.swift': 'swift',
            '.kt': 'kotlin'
        }
        
        for ext, lang in extension_map.items():
            if filename.endswith(ext):
                return lang
        
        return 'unknown'
    
    def _get_changed_lines(self, patch: str) -> set:
        """Extract line numbers that were changed from git patch"""
        changed_lines = set()
        if not patch:
            return changed_lines
        
        current_line = 0
        for line in patch.split('\n'):
            if line.startswith('@@'):
                # Parse hunk header to get line number
                import re
                match = re.search(r'\+(\d+)', line)
                if match:
                    current_line = int(match.group(1))
            elif line.startswith('+') and not line.startswith('+++'):
                changed_lines.add(current_line)
                current_line += 1
            elif not line.startswith('-'):
                current_line += 1
        
        return changed_lines
    
    def _calculate_overall_score(self, issues: List[CodeIssue]) -> float:
        """Calculate overall code quality score (0-100)"""
        if not issues:
            return 100.0
        
        # Weight issues by severity
        severity_weights = {
            'CRITICAL': 20,
            'HIGH': 10,
            'MEDIUM': 5,
            'LOW': 1
        }
        
        total_penalty = sum(
            severity_weights.get(issue.severity.value.upper(), 1) 
            for issue in issues
        )
        
        # Base score starts at 100 and decreases with issues
        score = max(0, 100 - total_penalty)
        return round(score, 1)
    
    async def _post_review_comments(self, repo, pr, result: CodeReviewResult):
        """Post review comments to GitHub PR"""
        try:
            # Group issues by file
            issues_by_file = {}
            for issue in result.issues:
                if issue.file_path not in issues_by_file:
                    issues_by_file[issue.file_path] = []
                issues_by_file[issue.file_path].append(issue)
            
            # Create review comments for each issue
            review_comments = []
            for file_path, file_issues in issues_by_file.items():
                for issue in file_issues:
                    comment_body = (
                        f"**{issue.issue_type.value.title()} Issue** "
                        f"({issue.severity.value.upper()})\n\n"
                        f"{issue.message}\n\n"
                        f"**Suggestion:** {issue.suggestion}\n\n"
                        f"*Confidence: {issue.confidence:.0%}*"
                    )
                    
                    review_comments.append({
                        'path': file_path,
                        'line': issue.line_number,
                        'body': comment_body
                    })
            
            # Create overall review summary
            summary = (
                f"## AI Code Review Summary\n\n"
                f"**Overall Score:** {result.overall_score}/100\n"
                f"**Issues Found:** {len(result.issues)}\n"
                f"**Processing Time:** {result.processing_time:.1f}s\n\n"
                f"### Issue Breakdown\n"
            )
            
            # Add issue counts by severity
            from collections import Counter
            severity_counts = Counter(issue.severity.value for issue in result.issues)
            for severity, count in severity_counts.items():
                summary += f"- {severity.title()}: {count}\n"
            
            if result.overall_score >= 80:
                summary += "\n✅ **Good job!** This code meets quality standards."
            elif result.overall_score >= 60:
                summary += "\n⚠️ **Needs improvement** - Please address the identified issues."
            else:
                summary += "\n❌ **Significant issues found** - Please review and fix before merging."
            
            # Post the review
            pr.create_review(
                body=summary,
                event="COMMENT",
                comments=review_comments[:10]  # Limit to 10 comments to avoid spam
            )
            
            logger.info(f"Posted review for PR #{pr.number} with {len(review_comments)} comments")
            
        except Exception as e:
            logger.error(f"Error posting review comments: {e}")
    
    async def setup_webhook(self, repo_name: str, webhook_url: str) -> bool:
        """Setup GitHub webhook for automatic PR analysis"""
        try:
            repo = self.github.get_repo(repo_name)
            
            # Check if webhook already exists
            existing_hooks = repo.get_hooks()
            for hook in existing_hooks:
                if hook.config.get('url') == webhook_url:
                    logger.info(f"Webhook already exists for {repo_name}")
                    return True
            
            # Create new webhook
            config = {
                'url': webhook_url,
                'content_type': 'json',
                'secret': Config.GITHUB_TOKEN[:20]  # Use first 20 chars as secret
            }
            
            events = ['pull_request', 'pull_request_review']
            
            repo.create_hook(
                name='web',
                config=config,
                events=events,
                active=True
            )
            
            logger.info(f"Successfully created webhook for {repo_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error setting up webhook for {repo_name}: {e}")
            return False
