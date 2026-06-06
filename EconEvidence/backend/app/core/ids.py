"""Deterministic-prefix ID generation using cryptographically secure randomness."""

from __future__ import annotations

import secrets
import string

# ── Prefix constants ──────────────────────────────────────────────────────

SOURCE_PREFIX = "src"
DOCUMENT_PREFIX = "doc"
VERSION_PREFIX = "ver"
SECTION_PREFIX = "sec"
CHUNK_PREFIX = "chk"
EVIDENCE_PREFIX = "evid"
PROVENANCE_PREFIX = "prov"
ENTITY_PREFIX = "ent"
MENTION_PREFIX = "mnt"
JOB_PREFIX = "job"
POLICY_PREFIX = "pol"
ISSUER_PREFIX = "iss"
CLASSIFICATION_PREFIX = "cls"
RELATION_PREFIX = "rel"
EXTRACTION_PREFIX = "ext"
INTENSITY_PREFIX = "int"
COMPARISON_PREFIX = "cmp"
SYNC_PREFIX = "syn"
DISCOVERY_PREFIX = "dsc"
ATTACHMENT_PREFIX = "att"

# Alphabet used for the random suffix (alphanumeric, no ambiguous chars).
_ALPHABET = string.ascii_lowercase + string.digits
_SUFFIX_LENGTH = 8


def generate_id(prefix: str) -> str:
    """Generate a unique identifier of the form ``{prefix}_{8_random_chars}``.

    Uses :mod:`secrets` for cryptographically secure randomness.

    Examples::

        generate_id("src")   # "src_a3k9f2m1"
        generate_id("doc")   # "doc_z7b2q5w0"
    """
    suffix = "".join(secrets.choice(_ALPHABET) for _ in range(_SUFFIX_LENGTH))
    return f"{prefix}_{suffix}"
