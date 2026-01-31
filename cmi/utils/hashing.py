"""Hashing utilities for payload deduplication and change detection."""

import hashlib
import json
from typing import Any


def compute_hash(payload: str | dict | Any, algorithm: str = "sha256") -> str:
    """Compute cryptographic hash of payload.

    Args:
        payload: The content to hash. Can be a string, dict, or any JSON-serializable object.
        algorithm: Hash algorithm to use. Defaults to "sha256".

    Returns:
        Hexadecimal digest of the hash (64 characters for SHA-256).

    Raises:
        ValueError: If algorithm is not supported.
        TypeError: If payload cannot be serialized to string.

    Example:
        >>> compute_hash("hello")
        '2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824'

        >>> compute_hash({"key": "value"})
        '...'
    """
    supported_algorithms = {"sha256", "sha384", "sha512", "md5", "sha1"}

    if algorithm not in supported_algorithms:
        raise ValueError(
            f"Unsupported algorithm: {algorithm}. "
            f"Supported: {', '.join(sorted(supported_algorithms))}"
        )

    # Convert payload to string if needed
    if isinstance(payload, str):
        content = payload
    elif isinstance(payload, (dict, list)):
        # Use sorted keys for consistent hashing
        content = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    else:
        content = str(payload)

    # Compute hash
    hasher = hashlib.new(algorithm)
    hasher.update(content.encode("utf-8"))

    return hasher.hexdigest()


def compute_hash_from_dict(data: dict, exclude_keys: list[str] | None = None) -> str:
    """Compute hash from dictionary, optionally excluding certain keys.

    Args:
        data: Dictionary to hash.
        exclude_keys: Keys to exclude from hashing (e.g., timestamps).

    Returns:
        SHA-256 hash of the filtered dictionary.

    Example:
        >>> compute_hash_from_dict({"a": 1, "ts": "2026-01-01"}, exclude_keys=["ts"])
        '...'
    """
    if exclude_keys:
        data = {k: v for k, v in data.items() if k not in exclude_keys}

    return compute_hash(data)


def is_valid_hash(hash_string: str, algorithm: str = "sha256") -> bool:
    """Validate if a string is a valid hash for the given algorithm.

    Args:
        hash_string: The hash string to validate.
        algorithm: The algorithm the hash should match.

    Returns:
        True if valid, False otherwise.
    """
    expected_lengths = {
        "md5": 32,
        "sha1": 40,
        "sha256": 64,
        "sha384": 96,
        "sha512": 128,
    }

    expected_length = expected_lengths.get(algorithm)
    if expected_length is None:
        return False

    if len(hash_string) != expected_length:
        return False

    # Check if all characters are valid hex
    try:
        int(hash_string, 16)
        return True
    except ValueError:
        return False
