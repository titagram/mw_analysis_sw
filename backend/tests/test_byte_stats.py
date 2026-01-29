"""Unit tests for byte statistics module."""

import pytest
from app.analyses.pipeline.byte_stats import (
    compute_histogram,
    compute_chi_square_uniform,
    compute_ioc,
    compute_printable_ratio,
    compute_serial_correlation,
    compute_byte_stats,
)


class TestHistogram:
    """Tests for histogram computation."""

    def test_single_byte_value(self):
        """Data with single byte value should have one non-zero bucket."""
        data = bytes([0x41] * 100)
        histogram = compute_histogram(data)
        
        assert histogram[0x41] == 100
        assert sum(histogram) == 100

    def test_uniform_distribution(self):
        """All byte values once should give uniform histogram."""
        data = bytes(range(256))
        histogram = compute_histogram(data)
        
        assert all(count == 1 for count in histogram)

    def test_empty_data(self):
        """Empty data should give all-zero histogram."""
        histogram = compute_histogram(b"")
        assert all(count == 0 for count in histogram)


class TestChiSquare:
    """Tests for chi-square statistic."""

    def test_uniform_distribution(self):
        """Uniform distribution should have low chi-square."""
        histogram = [4] * 256  # Perfect uniform
        chi_square = compute_chi_square_uniform(histogram, 256 * 4)
        assert chi_square == 0.0

    def test_non_uniform_high_chi_square(self):
        """Non-uniform distribution should have high chi-square."""
        histogram = [1024] + [0] * 255  # All one byte value
        chi_square = compute_chi_square_uniform(histogram, 1024)
        assert chi_square > 250000  # Very high


class TestIoC:
    """Tests for Index of Coincidence."""

    def test_single_byte_high_ioc(self):
        """Single byte value should have IoC = 1.0."""
        histogram = [1000] + [0] * 255
        ioc = compute_ioc(histogram, 1000)
        # IoC = n*(n-1) / N*(N-1) for same byte repeated
        expected = (1000 * 999) / (1000 * 999)
        assert abs(ioc - expected) < 0.0001

    def test_uniform_low_ioc(self):
        """Uniform distribution should have low IoC (~1/256)."""
        histogram = [4] * 256
        ioc = compute_ioc(histogram, 256 * 4)
        # Each bucket has 4, so 4*3 = 12 pairs per bucket
        # Total pairs = 1024 * 1023 = 1,047,552
        # Sum of pairs = 256 * 12 = 3,072
        expected = 3072 / (1024 * 1023)
        assert abs(ioc - expected) < 0.0001


class TestPrintableRatio:
    """Tests for printable character ratio."""

    def test_all_printable(self):
        """All printable ASCII should give ratio 1.0."""
        data = b"Hello World! This is a test."
        ratio = compute_printable_ratio(data)
        assert ratio == 1.0

    def test_no_printable(self):
        """All non-printable should give ratio 0.0."""
        data = bytes([0x00, 0x01, 0x02, 0x03, 0x7F, 0x80])
        ratio = compute_printable_ratio(data)
        assert ratio == 0.0

    def test_mixed(self):
        """Mixed data should give proportional ratio."""
        data = bytes([0x41, 0x42, 0x00, 0x01])  # 2 printable, 2 not
        ratio = compute_printable_ratio(data)
        assert ratio == 0.5

    def test_empty(self):
        """Empty data should give 0.0."""
        assert compute_printable_ratio(b"") == 0.0


class TestSerialCorrelation:
    """Tests for serial correlation."""

    def test_random_near_zero(self):
        """Random data should have serial correlation near 0."""
        import random
        random.seed(42)
        data = bytes(random.randint(0, 255) for _ in range(1000))
        corr = compute_serial_correlation(data)
        assert -0.1 < corr < 0.1

    def test_sequential_positive(self):
        """Sequential data should have positive correlation."""
        data = bytes(range(256)) * 4
        corr = compute_serial_correlation(data)
        assert corr > 0.5

    def test_short_data(self):
        """Very short data should return 0."""
        assert compute_serial_correlation(b"") == 0.0
        assert compute_serial_correlation(b"A") == 0.0


class TestByteStatsComplete:
    """Tests for complete byte stats computation."""

    def test_result_structure(self):
        """Result should have all expected fields."""
        data = bytes(range(256))
        result = compute_byte_stats(data)
        
        assert len(result.histogram_256) == 256
        assert isinstance(result.chi_square_uniform, float)
        assert isinstance(result.ioc, float)
        assert isinstance(result.printable_ratio, float)
        assert isinstance(result.serial_correlation, float)

    def test_to_dict(self):
        """to_dict should produce serializable output."""
        data = bytes(range(256))
        result = compute_byte_stats(data)
        d = result.to_dict()
        
        assert "histogram_256" in d
        assert "chi_square_uniform" in d
        assert "ioc" in d
        assert "printable_ratio" in d
        assert "serial_correlation" in d
