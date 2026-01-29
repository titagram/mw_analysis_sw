"""Entropy calculation module.

Computes Shannon entropy for file blocks with configurable block size
and non-zero ratio filtering.
"""

import math
from dataclasses import dataclass
from typing import Any


@dataclass
class EntropyBlock:
    """Single block entropy result."""
    offset: int
    h: float
    valid: bool


@dataclass
class EntropyResult:
    """Complete entropy analysis result."""
    block_size: int
    valid_blocks: int
    total_blocks: int
    avg: float
    max: float
    thresholds: dict[str, float]
    pct_blocks_gt_avg_ref: float
    pct_blocks_gt_max_ref: float
    max_cluster_gt_max_ref_blocks: int
    series: list[EntropyBlock]
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "block_size": self.block_size,
            "valid_blocks": self.valid_blocks,
            "total_blocks": self.total_blocks,
            "avg": round(self.avg, 4),
            "max": round(self.max, 4),
            "thresholds": {
                "avg_ref": self.thresholds["avg_ref"],
                "max_ref": self.thresholds["max_ref"],
            },
            "pct_blocks_gt_avg_ref": round(self.pct_blocks_gt_avg_ref, 4),
            "pct_blocks_gt_max_ref": round(self.pct_blocks_gt_max_ref, 4),
            "max_cluster_gt_max_ref_blocks": self.max_cluster_gt_max_ref_blocks,
            "series": [
                {"offset": b.offset, "h": round(b.h, 4), "valid": b.valid}
                for b in self.series
            ],
        }


# Reference thresholds for entropy classification
# Based on typical packed/encrypted malware analysis
DEFAULT_THRESHOLDS = {
    "avg_ref": 6.677,  # Average entropy threshold (typical for packed code)
    "max_ref": 7.199,  # Max entropy threshold (near-random data)
}


def calculate_shannon_entropy(data: bytes) -> float:
    """
    Calculate Shannon entropy for a byte sequence.
    
    Returns value between 0.0 (no entropy, e.g., all zeros) and 8.0 (maximum entropy).
    """
    if len(data) == 0:
        return 0.0
    
    # Count byte frequencies
    freq = [0] * 256
    for byte in data:
        freq[byte] += 1
    
    # Calculate entropy
    length = len(data)
    entropy = 0.0
    for count in freq:
        if count > 0:
            p = count / length
            entropy -= p * math.log2(p)
    
    return entropy


def is_valid_block(data: bytes, nonzero_ratio_min: float) -> bool:
    """
    Check if a block is valid for entropy calculation.
    
    A block is considered invalid if it has too many zero bytes
    (likely padding or uninitialized data).
    """
    if len(data) == 0:
        return False
    
    nonzero_count = sum(1 for b in data if b != 0)
    ratio = nonzero_count / len(data)
    return ratio >= nonzero_ratio_min


def find_max_cluster(values: list[bool]) -> int:
    """Find the maximum consecutive sequence of True values."""
    max_cluster = 0
    current_cluster = 0
    
    for v in values:
        if v:
            current_cluster += 1
            max_cluster = max(max_cluster, current_cluster)
        else:
            current_cluster = 0
    
    return max_cluster


def compute_entropy(
    data: bytes,
    block_size: int = 256,
    nonzero_ratio_min: float = 0.5,
    sliding_window: bool = False,
    sliding_step: int = 64,
    thresholds: dict[str, float] | None = None,
) -> EntropyResult:
    """
    Compute block-wise entropy for binary data.
    
    Args:
        data: Binary data to analyze
        block_size: Size of each block in bytes
        nonzero_ratio_min: Minimum ratio of non-zero bytes for a valid block
        sliding_window: If True, use sliding window instead of non-overlapping blocks
        sliding_step: Step size for sliding window (only if sliding_window=True)
        thresholds: Custom threshold values (default: DEFAULT_THRESHOLDS)
    
    Returns:
        EntropyResult with complete analysis
    """
    if thresholds is None:
        thresholds = DEFAULT_THRESHOLDS.copy()
    
    series: list[EntropyBlock] = []
    valid_entropies: list[float] = []
    
    # Calculate step size
    step = sliding_step if sliding_window else block_size
    
    # Process blocks
    offset = 0
    while offset < len(data):
        block = data[offset:offset + block_size]
        
        if len(block) < block_size // 2:
            # Skip blocks that are too small
            break
        
        valid = is_valid_block(block, nonzero_ratio_min)
        h = calculate_shannon_entropy(block)
        
        series.append(EntropyBlock(offset=offset, h=h, valid=valid))
        
        if valid:
            valid_entropies.append(h)
        
        offset += step
    
    # Calculate statistics
    total_blocks = len(series)
    valid_blocks = len(valid_entropies)
    
    if valid_blocks > 0:
        avg_entropy = sum(valid_entropies) / valid_blocks
        max_entropy = max(valid_entropies)
    else:
        avg_entropy = 0.0
        max_entropy = 0.0
    
    # Calculate percentage above thresholds
    avg_ref = thresholds["avg_ref"]
    max_ref = thresholds["max_ref"]
    
    blocks_gt_avg = [b for b in series if b.valid and b.h > avg_ref]
    blocks_gt_max = [b for b in series if b.valid and b.h > max_ref]
    
    pct_gt_avg = len(blocks_gt_avg) / valid_blocks if valid_blocks > 0 else 0.0
    pct_gt_max = len(blocks_gt_max) / valid_blocks if valid_blocks > 0 else 0.0
    
    # Find max cluster of blocks above max_ref threshold
    gt_max_flags = [b.valid and b.h > max_ref for b in series]
    max_cluster = find_max_cluster(gt_max_flags)
    
    return EntropyResult(
        block_size=block_size,
        valid_blocks=valid_blocks,
        total_blocks=total_blocks,
        avg=avg_entropy,
        max=max_entropy,
        thresholds=thresholds,
        pct_blocks_gt_avg_ref=pct_gt_avg,
        pct_blocks_gt_max_ref=pct_gt_max,
        max_cluster_gt_max_ref_blocks=max_cluster,
        series=series,
    )
