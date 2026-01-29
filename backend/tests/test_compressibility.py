"""Unit tests for compressibility module."""

import pytest
from app.analyses.pipeline.compressibility import compute_compressibility


class TestCompressibility:
    """Tests for compressibility computation."""

    def test_highly_compressible(self):
        """Repetitive data should be highly compressible."""
        data = b"A" * 10000
        result = compute_compressibility(data)
        
        assert result.algorithm == "zlib"
        assert result.ratio < 0.1  # Very compressible
        assert result.compressed_size_bytes < len(data)

    def test_random_incompressible(self):
        """Random data should be nearly incompressible."""
        import random
        random.seed(42)
        data = bytes(random.randint(0, 255) for _ in range(10000))
        result = compute_compressibility(data)
        
        # Random data may even expand slightly due to compression header
        assert 0.9 < result.ratio < 1.1

    def test_text_medium_compression(self):
        """Text should have medium compression ratio."""
        text = b"The quick brown fox jumps over the lazy dog. " * 100
        result = compute_compressibility(text)
        
        # Repetitive text compresses very well
        assert 0.01 < result.ratio < 0.5

    def test_empty_data(self):
        """Empty data should return zero values."""
        result = compute_compressibility(b"")
        
        assert result.ratio == 0.0
        assert result.compressed_size_bytes == 0

    def test_to_dict(self):
        """to_dict should produce serializable output."""
        result = compute_compressibility(b"test data")
        d = result.to_dict()
        
        assert "algorithm" in d
        assert "compressed_size_bytes" in d
        assert "ratio" in d

    def test_unsupported_algorithm(self):
        """Unsupported algorithm should raise ValueError."""
        with pytest.raises(ValueError):
            compute_compressibility(b"test", algorithm="unknown")
