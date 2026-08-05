"""Compatibility export of the repository's canonical governed-prior leaf."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import ModuleType


def _load_canonical() -> ModuleType:
    repository_root = Path(__file__).resolve().parents[4]
    if not (repository_root / "packages" / "e2p").is_dir():
        raise ImportError(
            f"canonical governed-prior package not found: {repository_root}"
        )
    root = str(repository_root)
    if root not in sys.path:
        sys.path.insert(0, root)
    return importlib.import_module("packages.e2p.application.prior_artifact")


_canonical = _load_canonical()

SELF_ATTESTED = _canonical.SELF_ATTESTED
REPOSITORY_VERIFIED = _canonical.REPOSITORY_VERIFIED
COMPILER_VERSION_KEY = _canonical.COMPILER_VERSION_KEY
GovernedPriorArtifact = _canonical.GovernedPriorArtifact
compute_prior_content_hash = _canonical.compute_prior_content_hash

__all__ = [
    "COMPILER_VERSION_KEY",
    "REPOSITORY_VERIFIED",
    "SELF_ATTESTED",
    "GovernedPriorArtifact",
    "compute_prior_content_hash",
]
