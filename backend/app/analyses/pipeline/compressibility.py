"""Compressibility analysis module.

Measures how well data compresses, which can indicate:
- Random/encrypted data: low compressibility (ratio near 1.0)
- Structured/repeated data: high compressibility (ratio near 0.0)
"""

import zlib
from dataclasses import dataclass
from typing import Any


@dataclass
class CompressibilityResult:
    """Compressibility analysis result."""
    algorithm: str
    compressed_size_bytes: int
    original_size_bytes: int
    ratio: float
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "algorithm": self.algorithm,
            "compressed_size_bytes": self.compressed_size_bytes,
            "ratio": round(self.ratio, 4),
        }


def compute_compressibility(
    data: bytes,
    algorithm: str = "zlib",
) -> CompressibilityResult:
    """
    Compute compressibility of binary data.
    
    Args:
        data: Binary data to analyze
        algorithm: Compression algorithm to use (currently only "zlib" supported)
    
    Returns:
        CompressibilityResult with compression ratio
    
    Note:
        ratio = compressed_size / original_size
        - ratio ≈ 1.0: data is incompressible (random/encrypted)
        - ratio < 0.5: data is highly compressible (structured)
        - ratio > 1.0: compression overhead exceeds savings (very small files)
    """
    if len(data) == 0:
        return CompressibilityResult(
            algorithm=algorithm,
            compressed_size_bytes=0,
            original_size_bytes=0,
            ratio=0.0,
        )
    
    if algorithm == "zlib":
        compressed = zlib.compress(data, level=9)
        compressed_size = len(compressed)
    else:
        raise ValueError(f"Unsupported compression algorithm: {algorithm}")
    
    original_size = len(data)
    ratio = compressed_size / original_size
    
    return CompressibilityResult(
        algorithm=algorithm,
        compressed_size_bytes=compressed_size,
        original_size_bytes=original_size,
        ratio=ratio,
    )
