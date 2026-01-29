"""Byte statistics module.

Computes various statistical measures on byte distributions:
- Histogram (256 buckets)
- Chi-square test against uniform distribution
- Index of Coincidence (IoC)
- Printable character ratio
- Serial correlation coefficient
"""

import math
from dataclasses import dataclass
from typing import Any


@dataclass
class ByteStatsResult:
    """Complete byte statistics result."""
    histogram_256: list[int]
    chi_square_uniform: float
    ioc: float
    printable_ratio: float
    serial_correlation: float
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "histogram_256": self.histogram_256,
            "chi_square_uniform": round(self.chi_square_uniform, 4),
            "ioc": round(self.ioc, 6),
            "printable_ratio": round(self.printable_ratio, 4),
            "serial_correlation": round(self.serial_correlation, 6),
        }


def compute_histogram(data: bytes) -> list[int]:
    """Compute byte frequency histogram (256 buckets)."""
    histogram = [0] * 256
    for byte in data:
        histogram[byte] += 1
    return histogram


def compute_chi_square_uniform(histogram: list[int], total_bytes: int) -> float:
    """
    Compute chi-square statistic against uniform distribution.
    
    A truly random byte sequence should have chi-square ≈ 255.
    Values significantly higher indicate non-uniform distribution.
    """
    if total_bytes == 0:
        return 0.0
    
    expected = total_bytes / 256.0
    chi_square = 0.0
    
    for observed in histogram:
        diff = observed - expected
        chi_square += (diff * diff) / expected
    
    return chi_square


def compute_ioc(histogram: list[int], total_bytes: int) -> float:
    """
    Compute Index of Coincidence (IoC).
    
    For random data: IoC ≈ 0.00390625 (1/256)
    For English text: IoC ≈ 0.0667
    For encrypted/compressed data: IoC ≈ 0.00390625
    """
    if total_bytes < 2:
        return 0.0
    
    sum_n_choose_2 = sum(count * (count - 1) for count in histogram)
    total_pairs = total_bytes * (total_bytes - 1)
    
    return sum_n_choose_2 / total_pairs if total_pairs > 0 else 0.0


def compute_printable_ratio(data: bytes) -> float:
    """
    Compute ratio of printable ASCII characters (0x20-0x7E).
    
    Useful for detecting text sections vs binary data.
    """
    if len(data) == 0:
        return 0.0
    
    printable_count = sum(1 for b in data if 0x20 <= b <= 0x7E)
    return printable_count / len(data)


def compute_serial_correlation(data: bytes) -> float:
    """
    Compute serial correlation coefficient between adjacent bytes.
    
    For random data: value should be close to 0
    For structured data: value will be significantly positive or negative
    """
    if len(data) < 2:
        return 0.0
    
    n = len(data)
    
    # Compute mean
    mean = sum(data) / n
    
    # Compute serial correlation
    sum_xy = sum(data[i] * data[i + 1] for i in range(n - 1))
    sum_x_sq = sum(b * b for b in data)
    sum_x = sum(data)
    
    numerator = n * sum_xy - sum_x * sum_x + n * data[-1] * data[0]
    denominator = n * sum_x_sq - sum_x * sum_x
    
    if denominator == 0:
        return 0.0
    
    return numerator / denominator


def compute_byte_stats(data: bytes) -> ByteStatsResult:
    """
    Compute all byte statistics for binary data.
    
    Args:
        data: Binary data to analyze
    
    Returns:
        ByteStatsResult with all computed statistics
    """
    if len(data) == 0:
        return ByteStatsResult(
            histogram_256=[0] * 256,
            chi_square_uniform=0.0,
            ioc=0.0,
            printable_ratio=0.0,
            serial_correlation=0.0,
        )
    
    histogram = compute_histogram(data)
    total_bytes = len(data)
    
    return ByteStatsResult(
        histogram_256=histogram,
        chi_square_uniform=compute_chi_square_uniform(histogram, total_bytes),
        ioc=compute_ioc(histogram, total_bytes),
        printable_ratio=compute_printable_ratio(data),
        serial_correlation=compute_serial_correlation(data),
    )
