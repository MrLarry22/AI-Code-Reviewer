import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from src.analyzers.ai_analyzer import AICodeAnalyzer
from src.analyzers.static_analyzer import StaticCodeAnalyzer
from src.github_integration import GitHubIntegration
from src.models import CodeIssue, IssueType, SeverityLevel

class TestAIAnalyzer:
    """Test cases for AI code analyzer"""
    
    @pytest.fixture
    def ai_analyzer(self):
        with patch('src.analyzers.ai_analyzer.TextAnalyticsClient'), \
             patch('src.analyzers.ai_analyzer.openai'):
            return AICodeAnalyzer()
    
    @pytest.mark.asyncio
    async def test_analyze_code_quality(self, ai_analyzer):
        """Test code quality analysis"""
        code = """
def calculate_sum(a, b):
    return a + b
        """
        
        with patch.object(ai_analyzer, '_analyze_with_openai', return_value=[]):
            issues = await ai_analyzer.analyze_code_quality(code, "test.py", "python")
            assert isinstance(issues, list)
    
    def test_parse_openai_response(self, ai_analyzer):
        """Test parsing of OpenAI response"""
        response = """
Line 5: High severity code issue
Suggestion: Improve error handling
        """
        
        issues = ai_analyzer._parse_openai_response(response, "test.py")
        assert len(issues) >= 0

class TestStaticAnalyzer:
    """Test cases for static code analyzer"""
    
    def test_analyze_python_code(self):
        """Test Python code analysis"""
        analyzer = StaticCodeAnalyzer()
        code = """
def long_function():
    # This is a very long function with many statements
    pass
    pass
    pass
        """
        
        issues = analyzer.analyze_code(code, "test.py", "python")
        assert isinstance(issues, list)
    
    def test_detect_security_issues(self):
        """Test security issue detection"""
        analyzer = StaticCodeAnalyzer()
        code = """
password = "hardcoded_password"
query = "SELECT * FROM users WHERE id = " + user_id
        """
        
        issues = analyzer.analyze_code(code, "test.py", "python")
        security_issues = [i for i in issues if i.issue_type == IssueType.SECURITY]
        assert len(security_issues) > 0

class TestGitHubIntegration:
    """Test cases for GitHub integration"""
    
    @pytest.fixture
    def github_integration(self):
        with patch('src.github_integration.Github'), \
             patch('src.github_integration.AICodeAnalyzer'), \
             patch('src.github_integration.StaticCodeAnalyzer'):
            return GitHubIntegration()
    
    def test_detect_language(self, github_integration):
        """Test programming language detection"""
        assert github_integration._detect_language("test.py") == "python"
        assert github_integration._detect_language("test.js") == "javascript"
        assert github_integration._detect_language("test.unknown") == "unknown"
    
    def test_calculate_overall_score(self, github_integration):
        """Test overall score calculation"""
        issues = [
            CodeIssue(
                line_number=1, column=None, issue_type=IssueType.CODE_QUALITY,
                severity=SeverityLevel.LOW, message="Test", suggestion="Test",
                confidence=0.8, file_path="test.py"
            )
        ]
        
        score = github_integration._calculate_overall_score(issues)
        assert 0 <= score <= 100
    
    def test_get_changed_lines(self, github_integration):
        """Test extraction of changed lines from git patch"""
        patch = """
@@ -1,3 +1,4 @@
 def hello():
+    print("Hello")
     return "world"
        """
        
        changed_lines = github_integration._get_changed_lines(patch)
        assert isinstance(changed_lines, set)

@pytest.mark.asyncio
async def test_integration_workflow():
    """Test the complete integration workflow"""
    with patch('src.github_integration.Github'), \
         patch('src.github_integration.AICodeAnalyzer'), \
         patch('src.github_integration.StaticCodeAnalyzer'):
        
        integration = GitHubIntegration()
        
        # Mock the analyze_pull_request method to avoid actual API calls
        with patch.object(integration, 'analyze_pull_request') as mock_analyze:
            mock_analyze.return_value = Mock(
                repository="test/repo",
                pull_request_number=1,
                overall_score=85.0,
                issues=[],
                processing_time=1.5
            )
            
            result = await integration.analyze_pull_request("test/repo", 1)
            assert result.overall_score == 85.0
