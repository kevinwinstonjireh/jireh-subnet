#!/bin/bash
# Run the Jireh subnet miner.
# Copy this to your machine alongside a .env containing GROQ_API_KEY.
# Registration: btcli subnets register --netuid $NETUID --wallet.name jireh_miner

set -e

NETUID=${NETUID:-""}
WALLET_NAME=${WALLET_NAME:-"jireh_miner"}
WALLET_HOTKEY=${WALLET_HOTKEY:-"default"}
PORT=${AXON_PORT:-8091}

if [ -z "$NETUID" ]; then
    echo "ERROR: Set NETUID environment variable before running."
    echo "  export NETUID=<subnet netuid>"
    exit 1
fi

cd "$(dirname "$0")/.."
mkdir -p logs

python subnet/miner.py \
    --netuid "$NETUID" \
    --wallet.name "$WALLET_NAME" \
    --wallet.hotkey "$WALLET_HOTKEY" \
    --subtensor.network finney \
    --axon.port "$PORT" \
    --logging.debug
