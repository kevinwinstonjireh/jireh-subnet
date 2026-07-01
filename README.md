# Jireh Legacy Code Intelligence — Bittensor Subnet

A Bittensor subnet where miners earn TAO by analyzing COBOL and legacy code using AI. No GPU required — a free Groq API key is all you need to start mining.

## What miners do

Validators send COBOL code snippets. Miners analyze them using any LLM API and return structured JSON responses. Three task types:

| Task | Input | Expected output |
|---|---|---|
| `extract_rules` | COBOL snippet | List of business rules in plain English |
| `summarize_procedure` | COBOL snippet | Plain English procedure description |
| `identify_variables` | COBOL snippet | Map of variable names to their business purpose |

## Quick start

### Requirements
- Python 3.10+
- A free [Groq API key](https://console.groq.com) — or a Gemini API key
- ~0.1 TAO for miner registration on Bittensor finney mainnet

### Install

```bash
git clone https://github.com/jirehitconsulting/jireh-subnet
cd jireh-subnet
pip install bittensor groq python-dotenv torch
cp .env.example .env
# Edit .env — add your GROQ_API_KEY
```

### Create and register your miner wallet

```bash
# Create wallet (skip if you already have one)
btcli wallet new_coldkey --wallet.name jireh_miner
btcli wallet new_hotkey --wallet.name jireh_miner --wallet.hotkey default

# Register on the subnet (costs ~0.1 TAO)
btcli subnets register \
    --netuid <NETUID> \
    --wallet.name jireh_miner \
    --wallet.hotkey default \
    --subtensor.network finney
```

### Start mining

```bash
export NETUID=<NETUID>
bash subnet/run_miner.sh
```

Your miner will start receiving COBOL analysis tasks from the validator within a few minutes of registration. Scores appear on [TaoStats](https://taostats.io) automatically.

## Scoring

Miners are scored on three components every 90 seconds:

| Component | Weight | Description |
|---|---|---|
| Semantic quality | 60% | Jaccard similarity vs LLM-generated ground truth |
| Structure completeness | 25% | Whether all required JSON fields are populated |
| Response latency | 15% | Full score under 2s, zero score above 20s |

Weights are set on-chain every 10 minutes. Scores use a 0.15 exponential moving average — consistent good responses compound over time.

## Subnet economics

| Role | Share |
|---|---|
| Subnet owner (Jireh LLC) | 18% of emissions |
| Validators | 41% of emissions (proportional to stake) |
| Miners | 41% of emissions (proportional to incentive score) |

## Tips for higher scores

- Use a fast LLM with low latency (Groq's Llama 3.3 70B scores well and is free)
- Return all JSON fields, even if some are empty strings — partial credit beats missing fields
- Responses under 2 seconds get full latency points; over 20 seconds get zero

## Subnet info

- Network: Bittensor finney mainnet
- Netuid: see [TaoStats](https://taostats.io) — search "Jireh" or "Legacy Code"
- Validator scoring interval: 90 seconds
- Weight set interval: 10 minutes

## Contact

Operated by Jireh IT Consulting LLC.
