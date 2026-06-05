# Quick Start Guide - Terraform Security Scanner

## Setup (5 minutes)

### 1. Install Dependencies

```bash
# Make sure you're in the project directory
cd terraform-misconfig

# Install with Poetry
poetry install
```

### 2. Get GitHub Token

1. Go to GitHub → Settings → Developer settings → Personal access tokens
2. Generate new token (classic)
3. Select scopes: `public_repo`, `read:org`
4. Copy the token

### 3. Set Environment Variable

```bash
export GITHUB_TOKEN=your_token_here
```

Or create `.env` file:
```bash
cp .env.example .env
# Edit .env and paste your token
```

## Usage Examples

### Test with Sample File

```bash
# Scan the included sample Terraform file
poetry run terraform-scanner scan-local data/sample_terraform
```

**Expected output:**
- 67 total checks
- 23 passed
- 44 failed
- Results saved to `data/results/scan_sample_terraform.json`

### Scan GitHub Repositories (10 repos for testing)

```bash
poetry run terraform-scanner scan --max-repos 10 --min-stars 100
```

This will:
1. Search GitHub for 10 Terraform repos (min 100 stars)
2. Clone them to `data/repos/`
3. Scan with Checkov
4. Generate results in `data/results/`:
   - `checkov_scans_*.json` - Full scan results
   - `violations_*.csv` - All violations
   - `summary_*.csv` - Summary stats
   - `raport_skanowania_*.md` - **Polish report for thesis**

### Full Scan (100 repos for research)

```bash
# This will take 30-60 minutes
poetry run terraform-scanner scan --max-repos 100 --min-stars 50
```

### View Configuration

```bash
poetry run terraform-scanner info
```

## Results Location

All results are saved in `data/results/`:

- **JSON** - Detailed machine-readable results
- **CSV** - For Excel/data analysis
- **Markdown** - Polish language report ready for your thesis

## Customization

Edit `config.yaml` to change:

```yaml
github:
  max_repos: 100        # Number of repos
  min_stars: 50         # Minimum GitHub stars
  topics:               # Filter by topics
    - aws
    - terraform

scanning:
  timeout_per_repo: 300  # Timeout in seconds

output:
  report_language: "pl"  # Polish report
```

## Troubleshooting

### "GitHub token not set"
```bash
export GITHUB_TOKEN=your_token_here
```

### "Checkov not found"
```bash
poetry install  # Reinstall dependencies
```

### Scan takes too long
```bash
# Reduce repos or increase timeout
poetry run terraform-scanner scan --max-repos 10
```

## Next Steps for Your Thesis

1. **Generate Dataset**
   ```bash
   poetry run terraform-scanner scan --max-repos 100
   ```

2. **Analyze Results**
   - Open `data/results/raport_skanowania_*.md` in your text editor
   - Import CSVs into Excel/Python for analysis
   - Use JSON for programmatic access

3. **Include in Thesis**
   - Copy relevant sections from the Markdown report
   - Create charts from CSV data
   - Reference the statistics in your analysis

## ML Integration (Future)

The architecture is ready for ML model integration:

```python
# Coming soon: ML predictor module
from scanner import MLPredictor

predictor = MLPredictor(model_path="external/ml_model")
ml_results = predictor.scan_repository(repo_path)

# Compare with Checkov
from scanner import Comparator
comparison = Comparator().compare(checkov_results, ml_results)
```

See README.md for more details on planned ML features.

## Commands Cheat Sheet

```bash
# Scan local directory
poetry run terraform-scanner scan-local ./path/to/terraform

# Scan GitHub repos
poetry run terraform-scanner scan --max-repos 50

# View config info
poetry run terraform-scanner info

# Cleanup cloned repos
poetry run terraform-scanner cleanup

# Get help
poetry run terraform-scanner --help
poetry run terraform-scanner scan --help
```

## For Your 2-Day Timeline

**Day 1:**
- ✅ Setup complete (you're done!)
- Run test scan: `poetry run terraform-scanner scan-local data/sample_terraform`
- Start main scan overnight: `poetry run terraform-scanner scan --max-repos 100`

**Day 2:**
- Check results in `data/results/`
- Review Polish report: `raport_skanowania_*.md`
- Analyze CSVs for statistics
- Write thesis chapter based on results

Good luck with your project! 🚀
