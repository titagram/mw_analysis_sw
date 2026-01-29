"""Pipeline aggregator module.

Orchestrates all analysis modules and produces the final MetricSet JSON.
"""

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from app.analyses.pipeline.byte_stats import compute_byte_stats
from app.analyses.pipeline.compressibility import compute_compressibility
from app.analyses.pipeline.entropy import compute_entropy
from app.analyses.pipeline.pe_struct import compute_pe_struct


def canonical_json(data: dict) -> str:
    """
    Serialize dict to canonical JSON for stable hashing.
    
    - Keys sorted
    - No whitespace
    - UTF-8 encoding
    """
    return json.dumps(data, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def compute_metrics_hash(metrics: dict) -> str:
    """Compute SHA-256 hash of canonical JSON metrics."""
    canonical = canonical_json(metrics)
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()


def run_pipeline(
    data: bytes,
    sha256: str,
    engine_version: str,
    parameters: dict[str, Any],
) -> dict[str, Any]:
    """
    Run the complete analysis pipeline on binary data.
    
    Args:
        data: Binary data to analyze
        sha256: Pre-computed SHA-256 hash of the data
        engine_version: Current analysis engine version
        parameters: Analysis parameters (block_size, nonzero_ratio_min, etc.)
    
    Returns:
        Complete MetricSet dictionary conforming to the schema
    """
    # Extract parameters with defaults
    block_size = parameters.get("block_size", 256)
    nonzero_ratio_min = parameters.get("nonzero_ratio_min", 0.5)
    sliding_window = parameters.get("sliding_window", False)
    sliding_step = parameters.get("sliding_step", 64)
    compressor = parameters.get("compressor", "zlib")
    
    # Run entropy analysis
    entropy_result = compute_entropy(
        data,
        block_size=block_size,
        nonzero_ratio_min=nonzero_ratio_min,
        sliding_window=sliding_window,
        sliding_step=sliding_step,
    )
    
    # Run byte statistics
    byte_stats_result = compute_byte_stats(data)
    
    # Run compressibility analysis
    compressibility_result = compute_compressibility(data, algorithm=compressor)
    
    # Run PE structure analysis
    pe_result = compute_pe_struct(data)
    
    # Compose MetricSet
    metrics: dict[str, Any] = {
        "meta": {
            "engine_version": engine_version,
            "parameters": parameters,
            "computed_at": datetime.now(timezone.utc).isoformat(),
        },
        "file": {
            "size_bytes": len(data),
            "sha256": sha256,
        },
        "entropy": entropy_result.to_dict(),
        "byte_stats": byte_stats_result.to_dict(),
        "compressibility": compressibility_result.to_dict(),
        "pe": pe_result.to_dict(),
    }
    
    return metrics
