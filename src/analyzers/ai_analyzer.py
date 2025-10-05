import asyncio
import logging
from typing import List, Dict, Any
from azure.cognitiveservices.language.textanalytics import TextAnalyticsClient
from azure.core.credentials import AzureKeyCredential
import openai
from src.config import Config
from src.models import CodeIssue, IssueType, SeverityLevel

logger = logging.getLogger(__name__)

class AICodeAnalyzer:
    """AI-powered code analysis using Azure Cognitive Services and OpenAI"""
    
    def __init__(self):
        self.text_analytics_client = TextAnalyticsClient(
            endpoint=Config.AZURE_COGNITIVE_SERVICES_ENDPOINT,
            credential=AzureKeyCredential(Config.AZURE_COGNITIVE_SERVICES_KEY)
        )
        openai.api_key = Config.OPENAI_API_KEY
    
    async def analyze_code_quality(self, code: str, file_path: str, language: str) -> List[CodeIssue]:
        """Analyze code quality using AI models"""
        try:
            # Run multiple analysis tasks concurrently
            tasks = [
                self._analyze_with_openai(code, file_path, language),
                self._analyze_sentiment_and_complexity(code, file_path),
                self._detect_security_issues(code, file_path, language)
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Combine results from all analyzers
            all_issues = []
            for result in results:
                if isinstance(result, list):
                    all_issues.extend(result)
                elif isinstance(result, Exception):
                    logger.error(f"Analysis error: {result}")
            
            return all_issues
            
        except Exception as e:
            logger.error(f"Error analyzing code quality: {e}")
            return []
    
    async def _analyze_with_openai(self, code: str, file_path: str, language: str) -> List[CodeIssue]:
        """Use OpenAI GPT model for code analysis"""
        try:
            prompt = f"""
            Analyze the following {language} code for quality issues, bugs, and improvements.
            Provide specific line numbers, issue types, severity levels, and suggestions.
            
            Code:
            ```{language}
            {code}
            ```
            
            Focus on:
            1. Code quality and maintainability
            2. Performance issues
            3. Potential bugs
            4. Best practices violations
            5. Security concerns
            
            Return your analysis in a structured format with line numbers.
            """
            
            response = await openai.ChatCompletion.acreate(
                model=Config.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are an expert code reviewer. Analyze code thoroughly and provide actionable feedback."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=2000,
                temperature=0.3
            )
            
            analysis_result = response.choices[0].message.content
            return self._parse_openai_response(analysis_result, file_path)
            
        except Exception as e:
            logger.error(f"OpenAI analysis error: {e}")
            return []
    
    async def _analyze_sentiment_and_complexity(self, code: str, file_path: str) -> List[CodeIssue]:
        """Use Azure Text Analytics for code sentiment and complexity analysis"""
        try:
            # Analyze code comments and documentation
            documents = [{"id": "1", "text": code[:5000]}]  # Limit to 5000 chars
            
            # Perform sentiment analysis on comments
            sentiment_response = self.text_analytics_client.analyze_sentiment(documents)
            
            issues = []
            for doc in sentiment_response:
                if doc.sentiment == "negative":
                    issues.append(CodeIssue(
                        line_number=1,
                        column=None,
                        issue_type=IssueType.MAINTAINABILITY,
                        severity=SeverityLevel.LOW,
                        message="Code contains negative sentiment in comments/documentation",
                        suggestion="Consider improving code documentation and comments for better readability",
                        confidence=doc.confidence_scores.negative,
                        file_path=file_path
                    ))
            
            return issues
            
        except Exception as e:
            logger.error(f"Azure Text Analytics error: {e}")
            return []
    
    async def _detect_security_issues(self, code: str, file_path: str, language: str) -> List[CodeIssue]:
        """Detect security issues in code"""
        issues = []
        lines = code.split('\n')
        
        # Common security patterns to check
        security_patterns = {
            'sql_injection': ['execute(', 'query(', 'raw('],
            'xss': ['innerHTML', 'eval(', 'document.write('],
            'hardcoded_secrets': ['password', 'api_key', 'secret', 'token'],
            'unsafe_imports': ['pickle', 'eval', 'exec']
        }
        
        for line_num, line in enumerate(lines, 1):
            line_lower = line.lower()
            
            for issue_type, patterns in security_patterns.items():
                for pattern in patterns:
                    if pattern in line_lower and not line.strip().startswith('#'):
                        issues.append(CodeIssue(
                            line_number=line_num,
                            column=line.find(pattern),
                            issue_type=IssueType.SECURITY,
                            severity=SeverityLevel.HIGH if 'injection' in issue_type else SeverityLevel.MEDIUM,
                            message=f"Potential {issue_type.replace('_', ' ')} vulnerability detected",
                            suggestion=f"Review line {line_num} for {issue_type.replace('_', ' ')} risks and implement proper sanitization",
                            confidence=0.8,
                            file_path=file_path
                        ))
        
        return issues
    
    def _parse_openai_response(self, response: str, file_path: str) -> List[CodeIssue]:
        """Parse OpenAI response and extract code issues"""
        issues = []
        
        # Simple parsing logic - in production, this would be more sophisticated
        lines = response.split('\n')
        current_issue = {}
        
        for line in lines:
            line = line.strip()
            if line.startswith('Line'):
                try:
                    line_num = int(line.split(':')[0].replace('Line', '').strip())
                    current_issue['line_number'] = line_num
                except:
                    continue
            elif 'severity' in line.lower():
                severity_map = {
                    'low': SeverityLevel.LOW,
                    'medium': SeverityLevel.MEDIUM,
                    'high': SeverityLevel.HIGH,
                    'critical': SeverityLevel.CRITICAL
                }
                for sev_text, sev_enum in severity_map.items():
                    if sev_text in line.lower():
                        current_issue['severity'] = sev_enum
                        break
            elif 'suggestion' in line.lower():
                current_issue['suggestion'] = line.split(':', 1)[1].strip() if ':' in line else line
                
                # Create issue if we have minimum required info
                if 'line_number' in current_issue:
                    issues.append(CodeIssue(
                        line_number=current_issue.get('line_number', 1),
                        column=None,
                        issue_type=IssueType.CODE_QUALITY,
                        severity=current_issue.get('severity', SeverityLevel.MEDIUM),
                        message=f"Code quality issue detected at line {current_issue.get('line_number', 1)}",
                        suggestion=current_issue.get('suggestion', 'Consider reviewing this code section'),
                        confidence=0.85,
                        file_path=file_path
                    ))
                    current_issue = {}
        
        return issues
