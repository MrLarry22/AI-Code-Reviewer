import re
import ast
import logging
from typing import List, Dict, Any
from src.models import CodeIssue, IssueType, SeverityLevel

logger = logging.getLogger(__name__)

class StaticCodeAnalyzer:
    """Static code analysis for detecting common code quality issues"""
    
    def __init__(self):
        self.python_patterns = self._load_python_patterns()
        self.javascript_patterns = self._load_javascript_patterns()
    
    def analyze_code(self, code: str, file_path: str, language: str) -> List[CodeIssue]:
        """Perform static analysis on code"""
        if language.lower() == 'python':
            return self._analyze_python_code(code, file_path)
        elif language.lower() in ['javascript', 'typescript']:
            return self._analyze_javascript_code(code, file_path)
        else:
            return self._analyze_generic_code(code, file_path)
    
    def _analyze_python_code(self, code: str, file_path: str) -> List[CodeIssue]:
        """Analyze Python code for quality issues"""
        issues = []
        lines = code.split('\n')
        
        try:
            # Parse AST for more sophisticated analysis
            tree = ast.parse(code)
            issues.extend(self._analyze_python_ast(tree, file_path))
        except SyntaxError as e:
            issues.append(CodeIssue(
                line_number=e.lineno or 1,
                column=e.offset,
                issue_type=IssueType.BUG_RISK,
                severity=SeverityLevel.CRITICAL,
                message=f"Syntax error: {e.msg}",
                suggestion="Fix the syntax error to make the code parseable",
                confidence=1.0,
                file_path=file_path
            ))
        
        # Line-by-line analysis
        for line_num, line in enumerate(lines, 1):
            issues.extend(self._check_python_line(line, line_num, file_path))
        
        return issues
    
    def _analyze_python_ast(self, tree: ast.AST, file_path: str) -> List[CodeIssue]:
        """Analyze Python AST for complex issues"""
        issues = []
        
        class CodeVisitor(ast.NodeVisitor):
            def visit_FunctionDef(self, node):
                # Check function complexity
                if len(node.body) > 20:
                    issues.append(CodeIssue(
                        line_number=node.lineno,
                        column=node.col_offset,
                        issue_type=IssueType.MAINTAINABILITY,
                        severity=SeverityLevel.MEDIUM,
                        message=f"Function '{node.name}' is too long ({len(node.body)} statements)",
                        suggestion="Consider breaking this function into smaller, more focused functions",
                        confidence=0.9,
                        file_path=file_path
                    ))
                
                # Check for too many parameters
                if len(node.args.args) > 5:
                    issues.append(CodeIssue(
                        line_number=node.lineno,
                        column=node.col_offset,
                        issue_type=IssueType.MAINTAINABILITY,
                        severity=SeverityLevel.LOW,
                        message=f"Function '{node.name}' has too many parameters ({len(node.args.args)})",
                        suggestion="Consider using a configuration object or breaking the function down",
                        confidence=0.8,
                        file_path=file_path
                    ))
                
                self.generic_visit(node)
            
            def visit_Try(self, node):
                # Check for empty except blocks
                for handler in node.handlers:
                    if not handler.body or (len(handler.body) == 1 and isinstance(handler.body[0], ast.Pass)):
                        issues.append(CodeIssue(
                            line_number=handler.lineno,
                            column=handler.col_offset,
                            issue_type=IssueType.BUG_RISK,
                            severity=SeverityLevel.HIGH,
                            message="Empty except block detected",
                            suggestion="Add proper error handling or logging in the except block",
                            confidence=0.95,
                            file_path=file_path
                        ))
                
                self.generic_visit(node)
        
        visitor = CodeVisitor()
        visitor.visit(tree)
        return issues
    
    def _check_python_line(self, line: str, line_num: int, file_path: str) -> List[CodeIssue]:
        """Check individual Python line for issues"""
        issues = []
        stripped = line.strip()
        
        # Check line length
        if len(line) > 120:
            issues.append(CodeIssue(
                line_number=line_num,
                column=120,
                issue_type=IssueType.STYLE,
                severity=SeverityLevel.LOW,
                message=f"Line too long ({len(line)} characters)",
                suggestion="Break long lines into multiple lines for better readability",
                confidence=0.9,
                file_path=file_path
            ))
        
        # Check for TODO/FIXME comments
        if 'TODO' in stripped or 'FIXME' in stripped:
            issues.append(CodeIssue(
                line_number=line_num,
                column=line.find('TODO') if 'TODO' in line else line.find('FIXME'),
                issue_type=IssueType.MAINTAINABILITY,
                severity=SeverityLevel.LOW,
                message="TODO/FIXME comment found",
                suggestion="Address the TODO/FIXME comment or create a proper issue",
                confidence=0.7,
                file_path=file_path
            ))
        
        # Check for print statements (potential debugging code)
        if re.search(r'\bprint\s*\(', stripped) and not stripped.startswith('#'):
            issues.append(CodeIssue(
                line_number=line_num,
                column=line.find('print'),
                issue_type=IssueType.CODE_QUALITY,
                severity=SeverityLevel.LOW,
                message="Print statement detected",
                suggestion="Consider using logging instead of print statements",
                confidence=0.8,
                file_path=file_path
            ))
        
        return issues
    
    def _analyze_javascript_code(self, code: str, file_path: str) -> List[CodeIssue]:
        """Analyze JavaScript/TypeScript code"""
        issues = []
        lines = code.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            issues.extend(self._check_javascript_line(line, line_num, file_path))
        
        return issues
    
    def _check_javascript_line(self, line: str, line_num: int, file_path: str) -> List[CodeIssue]:
        """Check individual JavaScript line for issues"""
        issues = []
        stripped = line.strip()
        
        # Check for console.log (potential debugging code)
        if 'console.log' in stripped and not stripped.startswith('//'):
            issues.append(CodeIssue(
                line_number=line_num,
                column=line.find('console.log'),
                issue_type=IssueType.CODE_QUALITY,
                severity=SeverityLevel.LOW,
                message="Console.log statement detected",
                suggestion="Remove console.log statements before production deployment",
                confidence=0.8,
                file_path=file_path
            ))
        
        # Check for eval usage
        if re.search(r'\beval\s*\(', stripped):
            issues.append(CodeIssue(
                line_number=line_num,
                column=line.find('eval'),
                issue_type=IssueType.SECURITY,
                severity=SeverityLevel.HIGH,
                message="Use of eval() detected",
                suggestion="Avoid using eval() as it poses security risks",
                confidence=0.95,
                file_path=file_path
            ))
        
        return issues
    
    def _analyze_generic_code(self, code: str, file_path: str) -> List[CodeIssue]:
        """Generic analysis for unsupported languages"""
        issues = []
        lines = code.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            # Check line length
            if len(line) > 120:
                issues.append(CodeIssue(
                    line_number=line_num,
                    column=120,
                    issue_type=IssueType.STYLE,
                    severity=SeverityLevel.LOW,
                    message=f"Line too long ({len(line)} characters)",
                    suggestion="Consider breaking long lines for better readability",
                    confidence=0.7,
                    file_path=file_path
                ))
        
        return issues
    
    def _load_python_patterns(self) -> Dict[str, Any]:
        """Load Python-specific analysis patterns"""
        return {
            'complexity_patterns': [
                r'for.*for.*for',  # Nested loops
                r'if.*if.*if',     # Deep nesting
            ],
            'anti_patterns': [
                r'except\s*:',     # Bare except
                r'import\s*\*',    # Star imports
            ]
        }
    
    def _load_javascript_patterns(self) -> Dict[str, Any]:
        """Load JavaScript-specific analysis patterns"""
        return {
            'anti_patterns': [
                r'==(?!=)',        # Equality without type checking
                r'var\s+',         # Use of var instead of let/const
            ]
        }
