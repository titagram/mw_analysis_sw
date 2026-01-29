"""Unit tests for pipeline aggregator."""

import json
import pytest
from app.analyses.pipeline.aggregator import (
    canonical_json,
    compute_metrics_hash,
    run_pipeline,
)


class TestCanonicalJson:
    """Tests for canonical JSON serialization."""

    def test_sorted_keys(self):
        """Keys should be sorted."""
        data = {"z": 1, "a": 2, "m": 3}
        result = canonical_json(data)
        assert result == '{"a":2,"m":3,"z":1}'

    def test_no_whitespace(self):
        """No extra whitespace."""
        data = {"key": "value", "list": [1, 2, 3]}
        result = canonical_json(data)
        assert " " not in result
        assert "\n" not in result

    def test_nested_sorting(self):
        """Nested dicts should have sorted keys."""
        data = {"outer": {"z": 1, "a": 2}}
        result = canonical_json(data)
        assert result == '{"outer":{"a":2,"z":1}}'


class TestMetricsHash:
    """Tests for metrics hash computation."""

    def test_consistent_hash(self):
        """Same input should produce same hash."""
        metrics = {"a": 1, "b": 2}
        hash1 = compute_metrics_hash(metrics)
        hash2 = compute_metrics_hash(metrics)
        assert hash1 == hash2

    def test_different_hash_for_different_data(self):
        """Different input should produce different hash."""
        hash1 = compute_metrics_hash({"a": 1})
        hash2 = compute_metrics_hash({"a": 2})
        assert hash1 != hash2

    def test_order_independent(self):
        """Key order should not affect hash."""
        hash1 = compute_metrics_hash({"a": 1, "b": 2})
        hash2 = compute_metrics_hash({"b": 2, "a": 1})
        assert hash1 == hash2

    def test_hash_is_sha256(self):
        """Hash should be 64 hex characters (SHA-256)."""
        hash_value = compute_metrics_hash({"test": "data"})
        assert len(hash_value) == 64
        assert all(c in "0123456789abcdef" for c in hash_value)


class TestRunPipeline:
    """Tests for complete pipeline execution."""

    def test_basic_pipeline(self):
        """Pipeline should produce valid MetricSet."""
        data = bytes(range(256)) * 4
        sha256 = "a" * 64
        
        result = run_pipeline(
            data=data,
            sha256=sha256,
            engine_version="1.0.0",
            parameters={"block_size": 256},
        )
        
        # Check structure
        assert "meta" in result
        assert "file" in result
        assert "entropy" in result
        assert "byte_stats" in result
        assert "compressibility" in result
        assert "pe" in result

    def test_meta_contains_version(self):
        """Meta should contain engine version."""
        result = run_pipeline(
            data=b"test",
            sha256="a" * 64,
            engine_version="2.0.0",
            parameters={},
        )
        
        assert result["meta"]["engine_version"] == "2.0.0"

    def test_file_info_correct(self):
        """File info should be correct."""
        data = b"x" * 1000
        sha256 = "b" * 64
        
        result = run_pipeline(
            data=data,
            sha256=sha256,
            engine_version="1.0.0",
            parameters={},
        )
        
        assert result["file"]["size_bytes"] == 1000
        assert result["file"]["sha256"] == sha256

    def test_parameters_passed_through(self):
        """Parameters should be included in meta."""
        params = {"block_size": 512, "compressor": "zlib"}
        
        result = run_pipeline(
            data=b"test",
            sha256="c" * 64,
            engine_version="1.0.0",
            parameters=params,
        )
        
        assert result["meta"]["parameters"]["block_size"] == 512

    def test_non_pe_file(self):
        """Non-PE file should have is_pe=False."""
        result = run_pipeline(
            data=b"not a PE file",
            sha256="d" * 64,
            engine_version="1.0.0",
            parameters={},
        )
        
        assert result["pe"]["is_pe"] is False
