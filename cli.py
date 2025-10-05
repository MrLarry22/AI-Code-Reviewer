import asyncio
import sys
import argparse
from src.github_integration import GitHubIntegration
from src.config import Config

async def main():
    """CLI entry point for the code review assistant"""
    parser = argparse.ArgumentParser(description="AI-Powered Code Review Assistant")
    parser.add_argument("--repo", required=True, help="Repository name (owner/repo)")
    parser.add_argument("--pr", type=int, required=True, help="Pull request number")
    parser.add_argument("--setup-webhook", help="Setup webhook URL")
    
    args = parser.parse_args()
    
    # Validate configuration
    if not Config.validate_config():
        print("Error: Configuration validation failed. Please check your environment variables.")
        sys.exit(1)
    
    github_integration = GitHubIntegration()
    
    try:
        if args.setup_webhook:
            print(f"Setting up webhook for {args.repo}...")
            success = await github_integration.setup_webhook(args.repo, args.setup_webhook)
            if success:
                print("✅ Webhook setup successfully!")
            else:
                print("❌ Failed to setup webhook")
                sys.exit(1)
        else:
            print(f"Analyzing PR #{args.pr} in {args.repo}...")
            result = await github_integration.analyze_pull_request(args.repo, args.pr)
            
            print("\n" + "="*50)
            print("AI CODE REVIEW RESULTS")
            print("="*50)
            print(f"Repository: {result.repository}")
            print(f"Pull Request: #{result.pull_request_number}")
            print(f"Commit SHA: {result.commit_sha}")
            print(f"Overall Score: {result.overall_score}/100")
            print(f"Issues Found: {len(result.issues)}")
            print(f"Processing Time: {result.processing_time:.1f}s")
            
            if result.issues:
                print(f"\n📋 ISSUES DETECTED ({len(result.issues)}):")
                print("-" * 40)
                
                for i, issue in enumerate(result.issues, 1):
                    severity_emoji = {
                        "critical": "🔴",
                        "high": "🟠", 
                        "medium": "🟡",
                        "low": "🔵"
                    }
                    
                    print(f"\n{i}. {severity_emoji.get(issue.severity.value, '⚪')} "
                          f"{issue.severity.value.upper()} - {issue.issue_type.value.title()}")
                    print(f"   📁 File: {issue.file_path}")
                    print(f"   📍 Line: {issue.line_number}")
                    print(f"   💬 {issue.message}")
                    print(f"   💡 Suggestion: {issue.suggestion}")
                    print(f"   🎯 Confidence: {issue.confidence:.0%}")
            else:
                print("\n✅ No issues detected! Great job!")
            
            print("\n" + "="*50)
            
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
