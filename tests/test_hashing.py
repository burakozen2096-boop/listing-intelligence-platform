"""Unit tests for the hashing utility."""

import pytest

from cmi.utils.hashing import compute_hash, compute_hash_from_dict, is_valid_hash


class TestComputeHash:
    """Tests for compute_hash function."""

    def test_returns_64_char_hex_string(self):
        """SHA-256 should return 64 character hex string."""
        result = compute_hash("test")
        assert len(result) == 64
        assert all(c in "0123456789abcdef" for c in result)

    def test_is_deterministic(self):
        """Same input should always produce same hash."""
        payload = "consistent input"
        hash1 = compute_hash(payload)
        hash2 = compute_hash(payload)
        assert hash1 == hash2

    def test_differs_for_different_input(self):
        """Different inputs should produce different hashes."""
        hash_a = compute_hash("input a")
        hash_b = compute_hash("input b")
        assert hash_a != hash_b

    def test_handles_empty_string(self):
        """Empty string should produce valid hash."""
        result = compute_hash("")
        assert len(result) == 64
        # Known SHA-256 of empty string
        assert result == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

    def test_handles_dict_input(self):
        """Dictionary input should be JSON-serialized and hashed."""
        payload = {"key": "value", "number": 42}
        result = compute_hash(payload)
        assert len(result) == 64

    def test_dict_hash_is_consistent(self):
        """Same dict should produce same hash regardless of key order."""
        payload1 = {"b": 2, "a": 1}
        payload2 = {"a": 1, "b": 2}
        assert compute_hash(payload1) == compute_hash(payload2)

    def test_handles_list_input(self):
        """List input should be JSON-serialized and hashed."""
        payload = [1, 2, 3, "test"]
        result = compute_hash(payload)
        assert len(result) == 64

    def test_handles_unicode(self):
        """Unicode strings should be handled correctly."""
        payload = "Türkçe karakterler: ğüşıöç"
        result = compute_hash(payload)
        assert len(result) == 64

    def test_unsupported_algorithm_raises(self):
        """Unsupported algorithm should raise ValueError."""
        with pytest.raises(ValueError, match="Unsupported algorithm"):
            compute_hash("test", algorithm="invalid")

    def test_md5_algorithm(self):
        """MD5 algorithm should return 32 character hash."""
        result = compute_hash("test", algorithm="md5")
        assert len(result) == 32

    def test_sha512_algorithm(self):
        """SHA-512 algorithm should return 128 character hash."""
        result = compute_hash("test", algorithm="sha512")
        assert len(result) == 128


class TestComputeHashFromDict:
    """Tests for compute_hash_from_dict function."""

    def test_excludes_specified_keys(self):
        """Excluded keys should not affect the hash."""
        data1 = {"a": 1, "timestamp": "2026-01-01"}
        data2 = {"a": 1, "timestamp": "2026-01-02"}

        hash1 = compute_hash_from_dict(data1, exclude_keys=["timestamp"])
        hash2 = compute_hash_from_dict(data2, exclude_keys=["timestamp"])

        assert hash1 == hash2

    def test_without_exclusions(self):
        """Without exclusions, all keys should be included."""
        data = {"a": 1, "b": 2}
        hash_with = compute_hash_from_dict(data)
        hash_direct = compute_hash(data)
        assert hash_with == hash_direct

    def test_empty_exclude_list(self):
        """Empty exclude list should include all keys."""
        data = {"a": 1, "b": 2}
        hash_result = compute_hash_from_dict(data, exclude_keys=[])
        hash_direct = compute_hash(data)
        assert hash_result == hash_direct


class TestIsValidHash:
    """Tests for is_valid_hash function."""

    def test_valid_sha256(self):
        """Valid SHA-256 hash should return True."""
        valid_hash = compute_hash("test")
        assert is_valid_hash(valid_hash, "sha256") is True

    def test_invalid_length(self):
        """Wrong length should return False."""
        assert is_valid_hash("abc123", "sha256") is False

    def test_invalid_characters(self):
        """Non-hex characters should return False."""
        invalid = "g" * 64  # 'g' is not a hex character
        assert is_valid_hash(invalid, "sha256") is False

    def test_valid_md5(self):
        """Valid MD5 hash should return True."""
        valid_hash = compute_hash("test", algorithm="md5")
        assert is_valid_hash(valid_hash, "md5") is True

    def test_unsupported_algorithm(self):
        """Unsupported algorithm should return False."""
        assert is_valid_hash("abc", "unsupported") is False
