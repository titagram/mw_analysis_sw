"""Unit tests for entropy calculation module."""

import pytest
from app.analyses.pipeline.entropy import (
    calculate_shannon_entropy,
    is_valid_block,
    compute_entropy,
    find_max_cluster,
)


class TestShannonEntropy:
    """Tests for Shannon entropy calculation."""

    def test_all_zeros_low_entropy(self):
        """Block with all zeros should have zero entropy."""
        data = bytes([0] * 256)
        entropy = calculate_shannon_entropy(data)
        assert entropy == 0.0

    def test_all_same_byte_zero_entropy(self):
        """Block with all same byte should have zero entropy."""
        data = bytes([0x41] * 256)
        entropy = calculate_shannon_entropy(data)
        assert entropy == 0.0

    def test_random_data_high_entropy(self):
        """Block with random-like data should have high entropy (near 8)."""
        # Use all 256 possible byte values
        data = bytes(range(256))
        entropy = calculate_shannon_entropy(data)
        assert 7.9 < entropy <= 8.0

    def test_repetitive_ascii_low_entropy(self):
        """Repetitive ASCII pattern should have low entropy."""
        data = b"AAABBBCCC" * 28 + b"AAA"  # 256 bytes
        entropy = calculate_shannon_entropy(data)
        assert entropy < 2.0

    def test_english_text_medium_entropy(self):
        """English text should have medium entropy (~4-5)."""
        text = b"The quick brown fox jumps over the lazy dog. " * 6
        data = text[:256]
        entropy = calculate_shannon_entropy(data)
        assert 3.0 < entropy < 5.5

    def test_empty_data_zero_entropy(self):
        """Empty data should return zero entropy."""
        assert calculate_shannon_entropy(b"") == 0.0


class TestBlockValidity:
    """Tests for block validity checking."""

    def test_all_zeros_invalid(self):
        """Block with all zeros should be invalid with default ratio."""
        data = bytes([0] * 256)
        assert is_valid_block(data, 0.5) is False

    def test_all_nonzero_valid(self):
        """Block with all non-zero values should be valid."""
        data = bytes([0x41] * 256)
        assert is_valid_block(data, 0.5) is True

    def test_half_zeros_valid(self):
        """Block with exactly 50% zeros should be valid at 0.5 ratio."""
        data = bytes([0] * 128 + [0x41] * 128)
        assert is_valid_block(data, 0.5) is True

    def test_half_zeros_invalid_high_ratio(self):
        """Block with 50% zeros should be invalid at 0.6 ratio."""
        data = bytes([0] * 128 + [0x41] * 128)
        assert is_valid_block(data, 0.6) is False

    def test_empty_block_invalid(self):
        """Empty block should be invalid."""
        assert is_valid_block(b"", 0.5) is False


class TestEntropyComputation:
    """Tests for complete entropy computation."""

    def test_basic_computation(self):
        """Test basic entropy computation on simple data."""
        # 512 bytes of mixed data
        data = bytes(range(256)) + bytes(range(256))
        result = compute_entropy(data, block_size=256)
        
        assert result.total_blocks == 2
        assert result.block_size == 256
        assert len(result.series) == 2

    def test_sliding_window(self):
        """Test sliding window entropy computation."""
        data = bytes(range(256)) * 4  # 1024 bytes
        
        result_normal = compute_entropy(data, block_size=256, sliding_window=False)
        result_sliding = compute_entropy(data, block_size=256, sliding_window=True, sliding_step=128)
        
        # Sliding window should produce more blocks
        assert result_sliding.total_blocks > result_normal.total_blocks

    def test_entropy_series_offsets(self):
        """Test that entropy series has correct offsets."""
        data = bytes(range(256)) * 4  # 1024 bytes
        result = compute_entropy(data, block_size=256)
        
        expected_offsets = [0, 256, 512, 768]
        actual_offsets = [point.offset for point in result.series]
        assert actual_offsets == expected_offsets

    def test_thresholds_detection(self):
        """Test that threshold crossing percentages are computed."""
        # Create data with known high entropy
        data = bytes(range(256)) * 4
        result = compute_entropy(data)
        
        assert 0.0 <= result.pct_blocks_gt_avg_ref <= 1.0
        assert 0.0 <= result.pct_blocks_gt_max_ref <= 1.0


class TestMaxCluster:
    """Tests for max cluster detection."""

    def test_no_cluster(self):
        """All False should return 0."""
        assert find_max_cluster([False, False, False]) == 0

    def test_single_true(self):
        """Single True should return 1."""
        assert find_max_cluster([False, True, False]) == 1

    def test_consecutive_trues(self):
        """Consecutive Trues should be counted."""
        assert find_max_cluster([True, True, True, False, True]) == 3

    def test_multiple_clusters(self):
        """Should return the largest cluster."""
        assert find_max_cluster([True, True, False, True, True, True, True, False]) == 4

    def test_empty_list(self):
        """Empty list should return 0."""
        assert find_max_cluster([]) == 0
