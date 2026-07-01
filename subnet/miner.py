"""
Jireh Legacy Code Intelligence — Subnet Miner

Analyzes COBOL code using Groq (primary) or Gemini (fallback).
Runs on CPU-only hardware; no GPU required.

Usage:
    python subnet/miner.py \
        --wallet.name jireh_miner --wallet.hotkey default \
        --netuid <NETUID> --subtensor.network finney \
        --axon.port 8091

Env vars required (from .env):
    GROQ_API_KEY or GEMINI_API_KEY
"""

import os
import re
import sys
import json
import time
import logging
import argparse
from typing import Tuple, Optional

import bittensor as bt
from dotenv import load_dotenv

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from subnet.protocol import CodeAnalysisSynapse
from subnet.neuron_config import METAGRAPH_SYNC_INTERVAL

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [Miner] %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler("logs/jireh_miner.log"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("jireh.miner")

GROQ_SYSTEM = (
    "You are a COBOL code analysis expert. Extract business rules, summarize procedures, "
    "and document variables from legacy COBOL programs. Respond with valid JSON only. "
    "Be concise and precise. Do not include markdown fences."
)

TASK_PROMPTS = {
    "extract_rules": (
        "Analyze this COBOL code and extract ALL business rules as plain English statements.\n"
        'Return JSON: {{"business_rules": ["rule 1", "rule 2", ...], "analysis_text": "brief summary"}}\n\n'
        "COBOL:\n{code}"
    ),
    "summarize_procedure": (
        "Summarize what this COBOL PROCEDURE DIVISION does in plain English.\n"
        'Return JSON: {{"procedure_summary": "...", "analysis_text": "..."}}\n\n'
        "COBOL:\n{code}"
    ),
    "identify_variables": (
        "Document the purpose of each important variable in this COBOL DATA DIVISION.\n"
        'Return JSON: {{"variable_map": {{"VAR-NAME": "purpose", ...}}, "analysis_text": "brief summary"}}\n\n'
        "COBOL:\n{code}"
    ),
}


class JirehMiner:
    def __init__(self, config: bt.config):
        self.config = config
        self.wallet = bt.wallet(config=config)
        self.subtensor = bt.subtensor(config=config)
        self.metagraph = self.subtensor.metagraph(config.netuid)
        self._setup_llm()
        self._last_metagraph_sync = time.time()

        self.axon = bt.axon(wallet=self.wallet, config=config)
        self.axon.attach(
            forward_fn=self.forward,
            blacklist_fn=self.blacklist,
            priority_fn=self.priority,
        )

        log.info(
            f"Jireh Miner ready | netuid={config.netuid} | "
            f"hotkey={self.wallet.hotkey.ss58_address[:12]}... | "
            f"LLM={self._llm_label}"
        )

    def _setup_llm(self):
        groq_key = os.getenv("GROQ_API_KEY")
        gemini_key = os.getenv("GEMINI_API_KEY")

        if groq_key:
            from groq import Groq
            self._groq = Groq(api_key=groq_key)
            self._gemini = None
            self._llm_label = "groq/llama-3.3-70b-versatile"
        elif gemini_key:
            from google import genai
            self._gemini_client = genai.Client(api_key=gemini_key)
            self._groq = None
            self._llm_label = "gemini-2.0-flash"
        else:
            raise EnvironmentError("Set GROQ_API_KEY or GEMINI_API_KEY in .env")

    def _call_llm(self, prompt: str) -> Tuple[str, float]:
        start = time.time()
        if self._groq:
            resp = self._groq.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": GROQ_SYSTEM},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.1,
                max_tokens=1024,
            )
            text = resp.choices[0].message.content
        else:
            from google import genai
            resp = self._gemini_client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt,
            )
            text = resp.text
        return text.strip(), time.time() - start

    def _parse_json(self, text: str) -> dict:
        text = text.strip()
        # Strip markdown fences if present
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except Exception:
                    pass
        return {}

    def forward(self, synapse: CodeAnalysisSynapse) -> CodeAnalysisSynapse:
        code = synapse.code_snippet
        task = synapse.task_type

        if not code or task not in TASK_PROMPTS:
            log.warning(f"Invalid request: task={task!r} code_len={len(code)}")
            return synapse

        prompt = TASK_PROMPTS[task].format(code=code)

        try:
            raw, elapsed = self._call_llm(prompt)
            parsed = self._parse_json(raw)

            synapse.business_rules = parsed.get("business_rules")
            synapse.procedure_summary = parsed.get("procedure_summary")
            synapse.variable_map = parsed.get("variable_map")
            synapse.analysis_text = parsed.get("analysis_text")
            synapse.model_used = self._llm_label
            synapse.processing_time_ms = round(elapsed * 1000, 1)

            rules_ct = len(synapse.business_rules or [])
            log.info(
                f"[{synapse.task_id[:8]}] {task} done in {elapsed:.2f}s | "
                f"rules={rules_ct} summary={'yes' if synapse.procedure_summary else 'no'}"
            )
        except Exception as exc:
            log.error(f"forward error [{synapse.task_id[:8]}]: {exc}")

        return synapse

    def blacklist(self, synapse: CodeAnalysisSynapse) -> Tuple[bool, str]:
        hotkey = synapse.dendrite.hotkey if synapse.dendrite else None
        if hotkey not in self.metagraph.hotkeys:
            return True, "unrecognized hotkey"
        uid = self.metagraph.hotkeys.index(hotkey)
        if not self.metagraph.validator_permit[uid]:
            return True, "sender lacks validator permit"
        return False, "OK"

    def priority(self, synapse: CodeAnalysisSynapse) -> float:
        hotkey = synapse.dendrite.hotkey if synapse.dendrite else None
        if hotkey not in self.metagraph.hotkeys:
            return 0.0
        uid = self.metagraph.hotkeys.index(hotkey)
        return float(self.metagraph.S[uid])

    def _maybe_sync_metagraph(self):
        if time.time() - self._last_metagraph_sync > METAGRAPH_SYNC_INTERVAL:
            try:
                self.metagraph = self.subtensor.metagraph(self.config.netuid)
                self._last_metagraph_sync = time.time()
                log.info(f"Metagraph synced — {len(self.metagraph.uids)} neurons")
            except Exception as exc:
                log.warning(f"Metagraph sync failed: {exc}")

    def run(self):
        self.axon.serve(
            netuid=self.config.netuid,
            subtensor=self.subtensor,
        ).start()
        log.info("Axon serving — waiting for validator queries...")

        try:
            while True:
                self._maybe_sync_metagraph()
                time.sleep(60)
        except KeyboardInterrupt:
            log.info("Miner stopped by user")
        finally:
            self.axon.stop()


def get_config() -> bt.config:
    parser = argparse.ArgumentParser(description="Jireh Subnet Miner")
    parser.add_argument("--netuid", type=int, required=True, help="Subnet netuid")
    bt.subtensor.add_args(parser)
    bt.logging.add_args(parser)
    bt.wallet.add_args(parser)
    bt.axon.add_args(parser)
    return bt.config(parser)


if __name__ == "__main__":
    cfg = get_config()
    bt.logging(config=cfg)
    miner = JirehMiner(config=cfg)
    miner.run()
