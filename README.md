# 🚀 Chashka Test Suite

A comprehensive LLM testing framework for evaluating spatial and logical reasoning capabilities across multiple language models using the OpenRouter API.

## 🎯 Features

- **Multi-Model Testing**: Test multiple LLMs simultaneously (GPT-4, Claude, Llama, Gemini, etc.)
- **Comprehensive Test Cases**: 45+ riddles and puzzles testing spatial reasoning, logical deduction, and pattern recognition
- **Beautiful Visualizations**: Interactive Plotly charts showing performance metrics
- **Detailed Analytics**: Statistical analysis, category breakdowns, and model comparisons
- **Retry Logic**: Automatic retry with exponential backoff for failed requests
- **Cost Tracking**: Monitor API usage and costs per model
- **Extensible**: Easy to add custom test cases via JSON or YAML

## 📊 Visualization Examples

The suite generates beautiful, interactive charts including:
- 🎯 Accuracy comparison bar charts
- ⏱️ Response time distributions
- 🗂️ Category performance heatmaps
- 📊 Confidence score distributions
- 📈 Comprehensive performance dashboard
- 💰 Cost analysis charts

## 🛠️ Installation

### Prerequisites

- Python 3.7+
- OpenRouter API key ([Get one here](https://openrouter.ai))

### Setup

1. **Clone the repository:**
```bash
git clone https://github.com/yourusername/chashka-test.git
cd chashka-test
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Configure API key:**
```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and add your OpenRouter API key
nano .env
```

Or set as environment variable:
```bash
export OPENROUTER_API_KEY="your_api_key_here"
```

## 🚦 Quick Start

### Basic Usage

Test multiple models with default settings:
```bash
python chashka_test.py --models claude-3-haiku gpt-3.5-turbo llama-3.1-70b
```

### Advanced Usage

```bash
# With custom parameters
python chashka_test.py \
    --models claude-3-sonnet gpt-4 gemini-pro \
    --retries 5 \
    --timeout 60 \
    --output-dir my_results \
    --verbose

# Without chart generation (faster)
python chashka_test.py --models claude-3-haiku --no-charts

# Using configuration file
python chashka_test.py --config config.yaml
```

## 📝 Command Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--models, -m` | List of models to test | Required |
| `--config, -c` | Path to configuration YAML file | None |
| `--retries, -r` | Number of retries for failed requests | 3 |
| `--timeout, -t` | Timeout for each request (seconds) | 30 |
| `--custom-tests` | Path to custom test cases YAML | None |
| `--output-dir, -o` | Output directory for results | results |
| `--generate-charts` | Generate visualization charts | True |
| `--no-charts` | Skip chart generation | False |
| `--verbose, -v` | Enable verbose output | False |
| `--list-models` | List available models and exit | - |
| `--api-key` | OpenRouter API key | From env |

## 🧪 Test Categories

The suite includes tests across multiple categories:

- **Spatial Position**: Tests understanding of relative positions and orientations
- **Shape Recognition**: Identifying and understanding geometric shapes
- **Movement Pattern**: Understanding motion and trajectories
- **Geometric Reasoning**: Mathematical and geometric problem solving
- **Logical Deduction**: Pure logical puzzles and reasoning
- **Metaphorical Thinking**: Understanding abstract comparisons

## 📊 Available Models

Popular models available through OpenRouter:

### Premium Models
- `gpt-4` - OpenAI GPT-4
- `gpt-4-turbo` - OpenAI GPT-4 Turbo
- `claude-3-opus` - Anthropic Claude 3 Opus
- `claude-3-sonnet` - Anthropic Claude 3 Sonnet
- `claude-3.5-sonnet` - Anthropic Claude 3.5 Sonnet

### Efficient Models
- `gpt-3.5-turbo` - OpenAI GPT-3.5 Turbo
- `claude-3-haiku` - Anthropic Claude 3 Haiku
- `gemini-pro` - Google Gemini Pro
- `gemini-flash` - Google Gemini 1.5 Flash

### Open Source Models
- `llama-3.1-70b` - Meta Llama 3.1 70B
- `llama-3.2-90b` - Meta Llama 3.2 90B
- `mixtral-8x7b` - Mistral Mixtral 8x7B
- `qwen-72b` - Alibaba Qwen 2.5 72B

List all available models:
```bash
python chashka_test.py --list-models
```

## 📁 Configuration File

Create a `config.yaml` for persistent settings:

```yaml
# OpenRouter Configuration
api_key: your_openrouter_api_key_here

# Models to test
models:
  - claude-3-haiku
  - gpt-3.5-turbo
  - llama-3.1-70b

# Test Configuration
retries: 3
timeout: 30
output_dir: results
generate_charts: true
verbose: false

# Optional: Custom test file
custom_tests: my_tests.yaml
```

## 🎨 Custom Test Cases

Add your own test cases in YAML format:

```yaml
tests:
  - id: custom_001
    category: logical_deduction
    difficulty: medium
    language: en
    question: "What has keys but no locks, space but no room, and you can enter but can't go inside?"
    answer: "Keyboard"
    answer_variants: ["A keyboard", "Computer keyboard"]
    explanation: "A keyboard has keys, spacebar, and Enter key"
    requires_spatial_reasoning: false
    max_tokens: 50
```

Load custom tests:
```bash
python chashka_test.py --models gpt-4 --custom-tests my_tests.yaml
```

## 📈 Output Structure

```
results/
├── session_20240315_143022/
│   ├── results.json           # Raw results and analysis
│   ├── summary.html           # Beautiful HTML summary
│   ├── dashboard.html         # Interactive dashboard
│   ├── accuracy_comparison.html
│   ├── response_times.html
│   ├── category_heatmap.html
│   ├── confidence_distribution.html
│   └── test_difficulty.html
```

## 🔧 Module Usage

You can also use individual modules programmatically:

```python
from llm_handler import LLMHandler
from test_cases import TestSuite
from results_analyzer import ResultsAnalyzer
from visualizer import ChartGenerator

# Initialize components
handler = LLMHandler(api_key="your_key")
suite = TestSuite()
analyzer = ResultsAnalyzer()

# Run tests
test = suite.get_random_tests(1)[0]
response = await handler.get_completion(
    model="claude-3-haiku",
    prompt=test.get_prompt(),
    max_tokens=100
)

# Analyze results
is_correct = test.evaluate_response(response)
confidence = test.get_confidence_score(response)
```

## 📊 Understanding Results

### Metrics Explained

- **Accuracy**: Percentage of correct answers
- **Response Time**: Average time to generate response
- **Confidence Score**: How well the answer matches expected format
- **Failure Rate**: Percentage of requests that failed
- **Token Usage**: Average tokens used per response

### Statistical Analysis

The suite performs various statistical tests:
- T-tests for model comparison
- Category performance analysis
- Difficulty scoring for each test
- Response time distribution analysis

## 🐛 Troubleshooting

### Common Issues

1. **API Key Error**
   ```
   Error: OpenRouter API key not provided!
   ```
   Solution: Set your API key in `.env` or via `--api-key`

2. **Rate Limiting**
   ```
   Error: Rate limit exceeded
   ```
   Solution: Increase `--retries` or add delay between requests

3. **Timeout Issues**
   ```
   Error: Request timeout
   ```
   Solution: Increase `--timeout` parameter

4. **Module Import Errors**
   ```
   ModuleNotFoundError: No module named 'plotly'
   ```
   Solution: Install all requirements: `pip install -r requirements.txt`

## 🤝 Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues.

### Adding Test Cases

1. Edit `test_cases.json` to add new riddles/puzzles
2. Ensure proper categorization and difficulty rating
3. Include answer variants for flexible evaluation

### Adding Visualizations

1. Edit `visualizer.py` to add new chart types
2. Follow the existing Plotly patterns
3. Update the dashboard if needed

## 📜 License

MIT License - feel free to use this for your LLM testing needs!

## 🙏 Acknowledgments

- Test cases inspired by Soviet-era children's magazines (Мурзилка, Чиж, Ёж)
- OpenRouter for providing unified LLM access
- Plotly for beautiful visualization capabilities

## 📞 Support

For issues or questions:
- Open an issue on GitHub
- Check the [OpenRouter documentation](https://openrouter.ai/docs)
- Review the example configurations in this README

---

Made with ❤️ for comprehensive LLM testing