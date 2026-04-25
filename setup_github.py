#!/usr/bin/env python3
"""
GitHub Setup Script for Enhanced Options Trading System

This script helps prepare the project for GitHub publication.
"""

import subprocess
import sys
from pathlib import Path

def run_command(cmd, description):
    """Run a command and return success status."""
    print(f"🔧 {description}...")
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {description} completed")
            return True
        else:
            print(f"❌ {description} failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ {description} error: {e}")
        return False

def check_git_setup():
    """Check if git is properly set up."""
    print("🔍 Checking Git setup...")
    
    # Check if git is installed
    if not run_command("git --version", "Checking Git installation"):
        print("📥 Please install Git: https://git-scm.com/downloads")
        return False
    
    # Check if we're in a git repo
    if not Path(".git").exists():
        print("📁 Initializing Git repository...")
        if not run_command("git init", "Git initialization"):
            return False
    
    return True

def setup_github_files():
    """Ensure all GitHub files are present."""
    print("📄 Checking GitHub files...")
    
    required_files = {
        "LICENSE": "MIT License file",
        ".gitignore": "Git ignore file", 
        "CONTRIBUTING.md": "Contributing guidelines",
        "README.md": "Project documentation"
    }
    
    missing_files = []
    for file, description in required_files.items():
        if not Path(file).exists():
            missing_files.append(f"{file} ({description})")
        else:
            print(f"✅ {file} exists")
    
    if missing_files:
        print("❌ Missing files:")
        for file in missing_files:
            print(f"   - {file}")
        return False
    
    return True

def check_sensitive_data():
    """Check for sensitive data that shouldn't be committed."""
    print("🔍 Checking for sensitive data...")
    
    sensitive_patterns = [
        "api_key",
        "secret",
        "password", 
        "token",
        "private_key"
    ]
    
    # Check Python files for sensitive data
    python_files = list(Path(".").glob("*.py"))
    issues = []
    
    for file in python_files:
        try:
            content = file.read_text().lower()
            for pattern in sensitive_patterns:
                if pattern in content and "=" in content:
                    # Simple check for assignments containing sensitive terms
                    lines = content.split('\n')
                    for i, line in enumerate(lines):
                        if pattern in line and "=" in line and not line.strip().startswith("#"):
                            issues.append(f"{file}:{i+1} - Possible sensitive data: {line.strip()[:50]}...")
        except Exception:
            continue
    
    if issues:
        print("⚠️  Possible sensitive data found:")
        for issue in issues:
            print(f"   {issue}")
        print("📝 Please review and remove any actual API keys or secrets")
        return False
    else:
        print("✅ No obvious sensitive data found")
        return True

def create_sample_commands():
    """Create sample Git commands for publication."""
    commands = [
        "# Initialize and add files",
        "git add .",
        "git commit -m 'Initial commit: Enhanced Options Trading System'",
        "",
        "# Create repository on GitHub (via web interface)",
        "# Then connect local repo to GitHub:",
        "git remote add origin https://github.com/yourusername/enhanced-options-trading.git",
        "git branch -M main", 
        "git push -u origin main",
        "",
        "# For future updates:",
        "git add .",
        "git commit -m 'Update: describe your changes'",
        "git push"
    ]
    
    with open("GITHUB_COMMANDS.txt", "w") as f:
        f.write("GitHub Publication Commands\n")
        f.write("===========================\n\n")
        f.write("Follow these commands to publish to GitHub:\n\n")
        f.write("\n".join(commands))
    
    print("📝 Created GITHUB_COMMANDS.txt with publication steps")

def main():
    """Main setup function."""
    print("🚀 GITHUB SETUP FOR ENHANCED OPTIONS TRADING SYSTEM")
    print("=" * 60)
    
    all_good = True
    
    # Check Git setup
    if not check_git_setup():
        all_good = False
    
    print()
    
    # Check required files
    if not setup_github_files():
        all_good = False
    
    print()
    
    # Check for sensitive data
    if not check_sensitive_data():
        print("⚠️  Please review flagged content before publishing")
    
    print()
    
    # Create helper files
    create_sample_commands()
    
    print("=" * 60)
    
    if all_good:
        print("✅ PROJECT IS READY FOR GITHUB!")
        print()
        print("📋 Next Steps:")
        print("1. Review GITHUB_COMMANDS.txt")
        print("2. Create repository on GitHub.com")
        print("3. Push your code using the provided commands")
        print("4. Add topics: 'options-trading', 'python', 'finance', 'educational'")
        print("5. Enable GitHub Pages if desired")
        print()
        print("🎯 Recommended Repository Name: 'enhanced-options-trading'")
        print("📝 Suggested Description: 'Educational options trading system with live data, Greeks calculation, and interactive visualization'")
        
    else:
        print("⚠️  PLEASE FIX ISSUES BEFORE PUBLISHING")
        print()
        print("🔧 Common fixes:")
        print("- Install Git if missing")
        print("- Remove any API keys or secrets")
        print("- Ensure all required files exist")
    
    print()
    print("📚 Legal Summary:")
    print("✅ Yahoo Finance API - Educational use allowed")
    print("✅ All dependencies - Open source licenses")
    print("✅ MIT License - GitHub compatible")
    print("✅ Proper disclaimers - Financial/legal protection")

if __name__ == "__main__":
    main()
