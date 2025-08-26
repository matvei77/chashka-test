# Chashka LLM Test Suite

A high-performance async testing framework for evaluating multiple LLMs simultaneously with beautiful visualizations.

## Features

- **Async/Batch Processing**: Tests multiple LLMs concurrently (5-10 at a time) for fast results
- **11 LLM Models**: Tests GPT-4, GPT-3.5, Claude 3 (Opus/Sonnet/Haiku), Gemini, Llama 3, Mistral models
- **Beautiful Visualizations**: Static PNG charts and HTML dashboards
- **Organized Data Storage**: Raw responses and cleaned metrics saved in structured folders

## Quick Start

### 1. Setup Environment

```bash
# Create virtual environment
python3 -m venv chashka_env
source chashka_env/bin/activate

# Install requirements
pip install -r requirements.txt
```

### 2. Configure API Keys

Create `.env` file:
```
OPENAI_API_KEY=your_openai_key
OPENROUTER_API_KEY=your_openrouter_key
```

### 3. Run Tests

```bash
# Run async LLM tests (limit to 3 test cases by default to save costs)
python test_and_record.py

# Creates data in:
# data/raw/session_YYYYMMDD_HHMMSS/     - Raw API responses
# data/cleaned/session_YYYYMMDD_HHMMSS/  - Processed results
```

### 4. Generate Visualizations

```bash
# Generate charts (uses latest session if not specified)
python visualize_and_save.py

# Or specify session:
python visualize_and_save.py --session 20250826_132651

# Creates visualizations in:
# data/visualizations/session_YYYYMMDD_HHMMSS/
#   ├── success_rates.png      - Bar chart of model performance
#   ├── response_times.png     - Violin plot of response times  
#   ├── error_analysis.png     - Error distribution charts
#   ├── performance_heatmap.png - Model vs Test case heatmap
#   ├── summary_report.png     - Comprehensive report
#   └── dashboard.html         - Interactive HTML dashboard
```

### 5. View Results

```bash
# Serve the dashboard locally
python -m http.server 8000 --directory data/visualizations/session_YYYYMMDD_HHMMSS
# Open: http://localhost:8000/dashboard.html
```

## File Structure

```
chashka-test/
├── test_and_record.py      # Async LLM testing engine
├── visualize_and_save.py   # Chart generation and reporting
├── test_cases.json         # Test questions (riddles, puzzles)
├── .env                    # API keys (create this)
├── data/                   # All test data stored here
│   ├── raw/               # Raw API responses
│   ├── cleaned/           # Processed results & metrics
│   └── visualizations/    # Charts & dashboards
└── requirements.txt        # Python dependencies
```

## Cost Control

- Default: Tests only 3 questions across all models
- Edit `limit_tests` parameter in `test_and_record.py` to adjust
- Batch size of 5 concurrent requests prevents rate limiting
- Failed API calls don't retry excessively (max 3 attempts)

## Testing Without API Keys

```bash
# Create mock data for testing visualizations
python create_test_data.py

# Then visualize as normal
python visualize_and_save.py
```

## Customization

### Add/Remove LLMs
Edit `LLM_CONFIGS` list in `test_and_record.py`

### Change Test Cases  
Modify `test_cases.json` or pass different test set to `test_all_llms()`

### Adjust Batch Size
Change `batch_size` parameter (default: 5) when creating `AsyncLLMTester`

## Output Examples

- **Success Rate Chart**: Colored bars showing each model's accuracy
- **Response Time Distribution**: Violin plots with statistical overlays
- **Performance Heatmap**: Model × Test case success matrix
- **Summary Report**: Complete one-page performance overview
- **HTML Dashboard**: All charts in a beautiful responsive layout