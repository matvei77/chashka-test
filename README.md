# 🧪 Chashka Test Suite

A streamlined LLM testing framework for evaluating language models on Russian riddles and spatial reasoning puzzles using the OpenRouter API.

## ✨ Features

- **Async Testing**: Concurrent testing of multiple LLMs with batch control
- **Russian Riddles**: Unique test suite of 50+ Russian загадки and spatial puzzles  
- **Smart Matching**: Normalized answer matching with variant support
- **Cost Tracking**: Real-time cost and token usage monitoring
- **Clean Visualizations**: Success rates, response times, cost analysis
- **Simple Design**: Just 2 main scripts - test and visualize

## 🚀 Quick Start

### 1. Setup

```bash
# Clone and install
git clone https://github.com/yourusername/chashka-test.git
cd chashka-test
pip install -r requirements.txt

# Configure API key
cp .env.example .env
# Edit .env and add your OPENROUTER_API_KEY
```

### 2. Run Tests

```bash
# Test all enabled models on 3 riddles (default)
python test_llms.py

# Test specific number of models/tests
python test_llms.py --models 2 --tests 5

# Adjust parameters
python test_llms.py --temperature 0.1 --max-tokens 50
```

### 3. Visualize Results

```bash
# Visualize latest session
python visualize.py

# Visualize specific session
python visualize.py --session 20250826_232210
```

## 📊 Understanding Results

### Success Metrics
- **Exact Match**: Answer matches expected exactly (after normalization)
- **Variant Match**: Answer matches one of the accepted variants
- **Match Types**: Tracked for diagnostic purposes

### Charts Generated
1. **Success Rates**: Bar chart comparing model performance
2. **Response Times**: Box plots showing speed distribution
3. **Cost Analysis**: Total cost and cost vs performance scatter
4. **Summary Report**: Comprehensive table with all metrics

### Typical Performance
- Russian riddles are challenging - 20-40% success is good
- Response times: 0.5-5 seconds depending on model
- Costs: ~$0.0001-0.001 per test

## 🔧 Configuration

### model_config.json
```json
{
  "models": [
    {
      "provider": "openrouter",
      "model": "openai/gpt-4",
      "name": "GPT-4",
      "cost_per_1m_input": 30.00,
      "cost_per_1m_output": 60.00,
      "enabled": true
    }
  ]
}
```

### test_cases.json
Contains 50+ test cases in categories:
- `spatial_position`: Relative positions and orientations
- `shape_recognition`: Geometric patterns
- `movement_pattern`: Motion and trajectories
- `geometric_reasoning`: Mathematical puzzles
- `logical_deduction`: Pure logic problems

## 📁 Project Structure

```
chashka-test/
├── test_llms.py           # Main testing script
├── visualize.py           # Visualization script
├── model_config.json      # Model configurations
├── test_cases.json        # Test riddles and puzzles
├── requirements.txt       # Python dependencies
├── .env.example          # Environment template
└── data/                 # Results directory
    ├── raw/              # Raw API responses
    ├── cleaned/          # Processed results
    └── visualizations/   # Generated charts
```

## 🎯 Design Philosophy

This project prioritizes:
1. **Simplicity**: Just 2 scripts, minimal abstractions
2. **Practicality**: Focus on what matters - testing and results
3. **Cost Awareness**: Track every token and dollar
4. **Russian Focus**: Unique evaluation on загадки

## 🔍 Answer Matching

The framework uses smart answer normalization:
- Lowercase conversion
- Punctuation removal
- Whitespace normalization
- Support for answer variants
- JSON response parsing

Future improvements could include morphological analysis with pymorphy2.

## 🐛 Troubleshooting

### Common Issues

1. **ModuleNotFoundError**: Install dependencies with `pip install -r requirements.txt`
2. **API Key Error**: Ensure OPENROUTER_API_KEY is set in .env
3. **Low Success Rates**: Normal for Russian riddles - they're challenging!
4. **Rate Limiting**: Reduce batch size with `--batch-size 3`

## 📈 Future Ideas

- Add confidence intervals with multiple runs
- Implement Russian morphological analysis
- Support for more structured output formats
- Statistical significance testing
- Web interface for results viewing

## 📜 License

MIT License - Use freely for your LLM testing needs!

---

Made with ❤️ for testing LLMs on Russian riddles