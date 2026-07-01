"""
Jireh Legacy Code Intelligence — Subnet Validator

Scores miners by querying them with COBOL analysis tasks,
comparing responses to LLM-generated ground truth, and setting
on-chain weights. As subnet owner, this validator determines
who earns TAO and collects the 18% owner take automatically.

Usage:
    python subnet/validator.py \
        --wallet.name jireh_owner --wallet.hotkey default \
        --netuid <NETUID> --subtensor.network finney

Env vars required (from .env):
    GROQ_API_KEY or GEMINI_API_KEY
"""

import os
import re
import sys
import json
import time
import random
import asyncio
import logging
from typing import Dict, List, Tuple, Optional

import bittensor as bt
import torch
from dotenv import load_dotenv

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from subnet.protocol import CodeAnalysisSynapse
from subnet.scoring import compute_score
from subnet.cobol_bank import get_random_sample
from subnet.neuron_config import (
    VALIDATOR_LOOP_INTERVAL,
    VALIDATOR_QUERY_TIMEOUT,
    VALIDATOR_SAMPLE_SIZE,
    WEIGHT_SET_INTERVAL,
    METAGRAPH_SYNC_INTERVAL,
    MOVING_AVERAGE_ALPHA,
    MIN_SCORE_THRESHOLD,
)

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [Validator] %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler("logs/jireh_validator.log"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("jireh.validator")

GROUND_TRUTH_SYSTEM = (
    "You are a senior COBOL architect with 30 years of experience. "
    "Produce thorough, accurate analysis of legacy COBOL programs. "
    "Respond with valid JSON only. No markdown fences."
)

GROUND_TRUTH_PROMPTS = {
    "extract_rules": (
        "Extract ALL business rules from this COBOL code as clear plain English statements. "
        "Include every condition, threshold, calculation, and decision branch.\n"
        'Return JSON: {{"business_rules": ["rule 1", "rule 2", ...], "analysis_text": "summary"}}\n\n'
        "COBOL:\n{code}"
    ),
    "summarize_procedure": (
        "Write a detailed plain English description of what this COBOL PROCEDURE DIVISION does. "
        "Cover the purpose, inputs, outputs, and key logic flow.\n"
        'Return JSON: {{"procedure_summary": "...", "analysis_text": "..."}}\n\n'
        "COBOL:\n{code}"
    ),
    "identify_variables": (
        "Document the business purpose of each significant variable in this COBOL DATA DIVISION. "
        "Use the variable name as the key and a clear business description as the value.\n"
        'Return JSON: {{"variable_map": {{"VAR-NAME": "purpose", ...}}, "analysis_text": "summary"}}\n\n'
        "COBOL:\n{code}"
    ),
}


class JirehValidator:
    def __init__(self, config: bt.config):
        self.config = config
        self.wallet = bt.wallet(config=config)
        self.subtensor = bt.subtensor(config=config)
        self.metagraph = self.subtensor.metagraph(config.netuid)
        self.dendrite = bt.dendrite(wallet=self.wallet)
        self._setup_llm()

        # uid -> exponential moving average score
        self.scores: Dict[int, float] = {}
        self._last_weight_set = 0.0
        self._last_metagraph_sync = time.time()
        self._round = 0

        log.info(
            f"Jireh Validator ready | netuid={config.netuid} | "
            f"hotkey={self.wallet.hotkey.ss58_address[:12]}... | "
            f"LLM={self._llm_label} | neurons={len(self.metagraph.uids)}"
        )

    def _setup_llm(self):
        groq_key = os.getenv("GROQ_API_KEY")
        gemini_key = os.getenv("GEMINI_API_KEY")

        if groq_key:
            from groq import Groq
            self._groq = Groq(api_key=groq_key)
            self._groq_key = groq_key
            self._llm_label = "groq/llama-3.3-70b-versatile"
        elif gemini_key:
            self._groq = None
            self._gemini_key = gemini_key
            self._llm_label = "gemini-2.0-flash"
        else:
            raise EnvironmentError("Set GROQ_API_KEY or GEMINI_API_KEY in .env")

    def _generate_ground_truth(self, code: str, task_type: str) -> str:
        prompt = GROUND_TRUTH_PROMPTS.get(task_type, GROUND_TRUTH_PROMPTS["extract_rules"])
        prompt = prompt.format(code=code)

        try:
            if self._groq:
                resp = self._groq.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[
                        {"role": "system", "content": GROUND_TRUTH_SYSTEM},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.0,
                    max_tokens=1500,
                )
                raw = resp.choices[0].message.content.strip()
            else:
                from google import genai
                client = genai.Client(api_key=self._gemini_key)
                resp = client.models.generate_content(
                    model="gemini-2.0-flash",
                    contents=prompt,
                )
                raw = resp.text.strip()

            raw = re.sub(r"^```(?:json)?\s*", "", raw)
            raw = re.sub(r"\s*```$", "", raw)
            parsed = json.loads(raw)

            parts = []
            if parsed.get("business_rules"):
                parts.extend(str(r) for r in parsed["business_rules"])
            if parsed.get("procedure_summary"):
                parts.append(parsed["procedure_summary"])
            if parsed.get("variable_map"):
                for k, v in parsed["variable_map"].items():
                    parts.append(f"{k}: {v}")
            if parsed.get("analysis_text"):
                parts.append(parsed["analysis_text"])
            return " ".join(parts)

        except Exception as exc:
            log.warning(f"Ground truth generation failed: {exc}")
            return ""

    async def _query_miners(
        self,
        axons: List[bt.axon],
        synapse: CodeAnalysisSynapse,
    ) -> List[Optional[CodeAnalysisSynapse]]:
        try:
            responses = await self.dendrite(
                axons=axons,
                synapse=synapse,
                timeout=VALIDATOR_QUERY_TIMEOUT,
            )
            return responses
        except Exception as exc:
            log.error(f"Dendrite query error: {exc}")
            return [None] * len(axons)

    def _update_score(self, uid: int, new_score: float):
        old = self.scores.get(uid, 0.0)
        self.scores[uid] = (1 - MOVING_AVERAGE_ALPHA) * old + MOVING_AVERAGE_ALPHA * new_score

    def _set_weights(self):
        if not self.scores:
            return

        uids = list(self.scores.keys())
        raw_weights = [max(0.0, self.scores[u]) for u in uids]

        # Zero out below-threshold miners
        raw_weights = [w if w >= MIN_SCORE_THRESHOLD else 0.0 for w in raw_weights]

        total = sum(raw_weights)
        if total == 0:
            log.warning("All miner scores below threshold — skipping weight update")
            return

        normalized = [w / total for w in raw_weights]

        uid_tensor = torch.tensor(uids, dtype=torch.int64)
        weight_tensor = torch.tensor(normalized, dtype=torch.float32)

        try:
            result = self.subtensor.set_weights(
                wallet=self.wallet,
                netuid=self.config.netuid,
                uids=uid_tensor,
                weights=weight_tensor,
                wait_for_inclusion=False,
                wait_for_finalization=False,
            )
            top_uid = uids[normalized.index(max(normalized))]
            log.info(
                f"Weights set — {len(uids)} miners | "
                f"top uid={top_uid} ({max(normalized)*100:.1f}%) | result={result}"
            )
        except Exception as exc:
            log.error(f"set_weights failed: {exc}")

        self._last_weight_set = time.time()

    def _sync_metagraph(self):
        try:
            self.metagraph = self.subtensor.metagraph(self.config.netuid)
            self._last_metagraph_sync = time.time()
            log.info(f"Metagraph synced — {len(self.metagraph.uids)} neurons")
        except Exception as exc:
            log.warning(f"Metagraph sync failed: {exc}")

    async def _scoring_round(self):
        self._round += 1
        sample = get_random_sample()
        code = sample["code_snippet"]
        task_type = sample["task_type"]

        log.info(f"[Round {self._round}] Sample: {sample['id']} | task: {task_type}")

        # Build ground truth text for scoring
        ground_truth = self._generate_ground_truth(code, task_type)
        if not ground_truth:
            log.warning("Empty ground truth — skipping round")
            return

        # Pick miners to query
        all_uids = self.metagraph.uids.tolist()
        miner_uids = [
            uid for uid in all_uids
            if not self.metagraph.validator_permit[uid]
        ][:VALIDATOR_SAMPLE_SIZE]

        if not miner_uids:
            log.info("No miners found in metagraph yet")
            return

        axons = [self.metagraph.axons[uid] for uid in miner_uids]
        synapse = CodeAnalysisSynapse.new_request(code, task_type)

        query_start = time.time()
        responses = await self._query_miners(axons, synapse)
        query_elapsed = time.time() - query_start

        scored = 0
        for uid, resp in zip(miner_uids, responses):
            if resp is None or resp.dendrite.status_code != 200:
                self._update_score(uid, 0.0)
                continue

            resp_time_s = (resp.processing_time_ms or 0) / 1000.0
            miner_dict = resp.deserialize()

            score = compute_score(
                miner_response=miner_dict,
                ground_truth_text=ground_truth,
                task_type=task_type,
                response_time_s=resp_time_s,
            )
            self._update_score(uid, score)
            scored += 1

            log.debug(
                f"  uid={uid} score={score:.4f} "
                f"time={resp_time_s:.1f}s model={miner_dict.get('model_used','?')}"
            )

        log.info(
            f"[Round {self._round}] Scored {scored}/{len(miner_uids)} miners "
            f"in {query_elapsed:.1f}s | sample={sample['id']}"
        )

        # Periodically log leaderboard
        if self._round % 5 == 0 and self.scores:
            top = sorted(self.scores.items(), key=lambda x: x[1], reverse=True)[:5]
            leaderboard = " | ".join(f"uid={u} {s:.4f}" for u, s in top)
            log.info(f"Leaderboard top-5: {leaderboard}")

    async def run(self):
        log.info("Validator loop starting...")

        while True:
            loop_start = time.time()

            if time.time() - self._last_metagraph_sync > METAGRAPH_SYNC_INTERVAL:
                self._sync_metagraph()

            await self._scoring_round()

            if time.time() - self._last_weight_set > WEIGHT_SET_INTERVAL:
                self._set_weights()

            elapsed = time.time() - loop_start
            sleep_for = max(0, VALIDATOR_LOOP_INTERVAL - elapsed)
            if sleep_for > 0:
                await asyncio.sleep(sleep_for)


def get_config() -> bt.config:
    parser = argparse.ArgumentParser(description="Jireh Subnet Validator")
    parser.add_argument("--netuid", type=int, required=True, help="Subnet netuid")
    bt.subtensor.add_args(parser)
    bt.logging.add_args(parser)
    bt.wallet.add_args(parser)
    return bt.config(parser)


if __name__ == "__main__":
    import argparse
    cfg = get_config()
    bt.logging(config=cfg)
    validator = JirehValidator(config=cfg)
    asyncio.run(validator.run())
