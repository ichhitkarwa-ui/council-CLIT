"""Council system configuration constants."""

# Ollama
OLLAMA_URL = "http://localhost:11434"
MODEL_NAME = "mistral"

# Token limits
MAX_TOKENS_GENERATION = 300
MAX_TOKENS_EVALUATION = 250
MAX_TOKENS_MUTATION = 200
MAX_TOKENS_SYNTHESIS = 500

# Council
DEFAULT_AGENT_COUNT = 6
DEFAULT_GENERATIONS = 2
DEEP_GENERATIONS = 3

# Persistence
GENOME_DB_PATH = "~/.council/genome.json"
