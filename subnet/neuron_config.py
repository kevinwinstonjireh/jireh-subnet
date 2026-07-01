# Jireh Legacy Code Intelligence — Subnet Constants

NETWORK = "finney"                      # Bittensor mainnet
WALLET_NAME = "jireh_owner"
WALLET_HOTKEY = "default"

# Filled in after subnet registration (btcli subnets register)
NETUID = None

# Validator loop settings
VALIDATOR_LOOP_INTERVAL = 90            # seconds between scoring rounds
VALIDATOR_QUERY_TIMEOUT = 30.0          # per-miner response deadline
VALIDATOR_SAMPLE_SIZE = 50              # max miners queried per round
WEIGHT_SET_INTERVAL = 600               # set on-chain weights every 10 minutes
METAGRAPH_SYNC_INTERVAL = 600           # resync every 10 minutes

# EMA smoothing for per-miner scores (lower = more responsive to recent)
MOVING_AVERAGE_ALPHA = 0.15

# Scoring weights (must sum to 1.0)
SCORE_WEIGHT_SEMANTIC = 0.60
SCORE_WEIGHT_STRUCTURE = 0.25
SCORE_WEIGHT_LATENCY = 0.15

# Latency scoring thresholds (seconds)
LATENCY_FULL_SCORE_S = 2.0
LATENCY_ZERO_SCORE_S = 20.0

# Minimum score to receive non-zero weight
MIN_SCORE_THRESHOLD = 0.05

# Subnet owner take — set during registration
OWNER_TAKE = 0.18
