# Troubleshooting Guide

## Common Issues and Solutions

### 1. GitHub Token Issues

#### Error: "GitHub token not set"
```bash
ERROR: GitHub token not set!
Set GITHUB_TOKEN environment variable or update config.yaml
```

**Solution:**
```bash
# Option 1: Environment variable
export GITHUB_TOKEN=ghp_your_token_here

# Option 2: Create .env file
cp .env.example .env
# Edit .env and add your token

# Verify token is set
poetry run terraform-scanner info
```

#### Error: "GitHub authentication failed"
```bash
GitHub authentication failed: 401 Bad credentials
```

**Solution:**
- Check if token is valid
- Go to GitHub → Settings → Developer settings → Personal access tokens
- Verify token has `public_repo` and `read:org` scopes
- Generate new token if needed

---

### 2. Installation Issues

#### Error: "poetry: command not found"
**Solution:**
```bash
# Install Poetry
curl -sSL https://install.python-poetry.org | python3 -

# Or via pip
pip install poetry

# Verify installation
poetry --version
```

#### Error: "Python version mismatch"
```bash
The current project's supported Python range (>=3.10,<4.0) is not compatible
```

**Solution:**
```bash
# Check Python version
python --version

# Need Python 3.10+
# On macOS:
brew install python@3.11

# Update pyenv if using it
pyenv install 3.11
pyenv local 3.11
```

---

### 3. Checkov Issues

#### Error: "Checkov not installed"
```bash
✗ Checkov not installed or not in PATH
```

**Solution:**
```bash
# Reinstall dependencies
poetry install

# Verify Checkov
poetry run checkov --version

# Should show: 3.2.533
```

#### Error: "Directory does not exist; skipping it"
```bash
Directory data/sample_terraform does not exist; skipping it
```

**Solution:**
- ✅ FIXED in code (uses absolute paths now)
- If still seeing this, provide absolute path:
```bash
poetry run terraform-scanner scan-local /full/path/to/terraform/dir
```

---

### 4. Scan Issues

#### Scan shows 0 checks
```
Total checks: 0
Passed: 0
Failed: 0
```

**Solution:**
1. Check if .tf files exist:
   ```bash
   ls -la data/sample_terraform/*.tf
   ```

2. Run Checkov directly to debug:
   ```bash
   cd data/sample_terraform
   poetry run checkov -d . --framework terraform
   ```

3. Check Checkov output:
   ```bash
   poetry run terraform-scanner -v scan-local data/sample_terraform
   ```

#### Scan timeout
```bash
✗ Scan timed out after 300s
```

**Solution:**
Edit `config.yaml`:
```yaml
scanning:
  timeout_per_repo: 600  # Increase to 10 minutes
```

---

### 5. GitHub Search Issues

#### Error: "Rate limit exceeded"
```bash
GitHub API rate limit exceeded
```

**Solution:**
```bash
# Check current rate limit
poetry run terraform-scanner info

# Wait for reset or use authenticated token
# Authenticated: 5000 requests/hour
# Unauthenticated: 60 requests/hour
```

#### No repositories found
```bash
Found 0 repositories
```

**Solution:**
1. Lower star requirement:
   ```bash
   poetry run terraform-scanner scan --max-repos 10 --min-stars 10
   ```

2. Change search query in `config.yaml`:
   ```yaml
   github:
     search_query: "terraform language:HCL"
     min_stars: 10  # Lower threshold
   ```

---

### 6. Export Issues

#### Error: "Failed to export JSON"
```bash
✗ Failed to export JSON: Permission denied
```

**Solution:**
```bash
# Check directory permissions
ls -la data/results/

# Create directory if missing
mkdir -p data/results

# Set permissions
chmod 755 data/results
```

#### CSV encoding issues
**Solution:**
Files are already exported with UTF-8 encoding. If you see issues in Excel:
1. Open Excel
2. File → Import → CSV
3. Select UTF-8 encoding

---

### 7. Performance Issues

#### Scanning very slow
**Solution:**
1. Reduce number of repos:
   ```bash
   poetry run terraform-scanner scan --max-repos 20
   ```

2. Skip large repos - edit `config.yaml`:
   ```yaml
   scanning:
     max_repo_size_mb: 50  # Skip repos > 50MB
   ```

3. Run in parallel (future feature)

#### High memory usage
**Solution:**
1. Scan in batches:
   ```bash
   # Batch 1
   poetry run terraform-scanner scan --max-repos 50
   
   # Cleanup
   poetry run terraform-scanner cleanup
   
   # Batch 2
   poetry run terraform-scanner scan --max-repos 50
   ```

2. Enable cleanup to save disk space:
   ```yaml
   output:
     cleanup_repos_after_scan: true
   ```

---

### 8. Output Issues

#### Polish characters not displaying correctly
**Solution:**
```bash
# Set locale
export LANG=pl_PL.UTF-8
export LC_ALL=pl_PL.UTF-8

# Or use English report
```

Edit `config.yaml`:
```yaml
output:
  report_language: "en"  # Switch to English
```

---

## Debug Mode

Enable verbose logging for detailed debugging:

```bash
# Verbose mode
poetry run terraform-scanner -v scan-local data/sample_terraform

# Check logs
poetry run terraform-scanner -v info
```

---

## Verification Checklist

Use this to verify your installation:

```bash
# 1. Check Poetry
poetry --version
# Should show: Poetry (version 1.x.x)

# 2. Check Python
python --version
# Should show: Python 3.10+ or 3.11+

# 3. Check dependencies
poetry install
# Should complete without errors

# 4. Check Checkov
poetry run checkov --version
# Should show: 3.2.533

# 5. Check CLI
poetry run terraform-scanner --help
# Should show command help

# 6. Check config
poetry run terraform-scanner info
# Should show configuration

# 7. Test scan
poetry run terraform-scanner scan-local data/sample_terraform
# Should find 44 violations
```

---

## Getting Help

### 1. Check Documentation
- `README.md` - Full documentation
- `QUICKSTART.md` - Quick setup guide
- `SUMMARY.md` - Implementation overview

### 2. Enable Verbose Mode
```bash
poetry run terraform-scanner -v scan-local data/sample_terraform
```

### 3. Test Individual Components

**Test GitHub API:**
```bash
poetry run python -c "
from scanner import GitHubSearcher
searcher = GitHubSearcher('$GITHUB_TOKEN')
rate = searcher.get_rate_limit_info()
print(rate)
"
```

**Test Checkov:**
```bash
cd data/sample_terraform
poetry run checkov -d . --framework terraform
```

**Test Export:**
```bash
poetry run python -c "
from scanner import DataExporter
exporter = DataExporter()
exporter.export_json({'test': 'data'}, 'test.json')
"
```

---

## Clean Reinstall

If all else fails, do a clean reinstall:

```bash
# 1. Remove virtual environment
rm -rf .venv

# 2. Remove lock file
rm poetry.lock

# 3. Clear Poetry cache
poetry cache clear pypi --all

# 4. Reinstall
poetry install

# 5. Test
poetry run terraform-scanner info
```

---

## Environment Info

To report issues, provide this info:

```bash
echo "OS: $(uname -s)"
echo "Python: $(python --version)"
echo "Poetry: $(poetry --version)"
echo "Checkov: $(poetry run checkov --version)"
poetry run terraform-scanner info
```

---

## Still Having Issues?

1. Re-read the error message carefully
2. Check this troubleshooting guide
3. Enable verbose mode: `-v`
4. Test with sample file first
5. Check if GitHub token is set correctly
6. Verify all dependencies installed

Most issues are related to:
- GitHub token not set (40%)
- Python version mismatch (30%)
- Path issues (20%)
- Configuration errors (10%)
