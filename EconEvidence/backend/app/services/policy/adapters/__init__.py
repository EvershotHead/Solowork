"""Policy source adapters – adapter classes, data models, and registry."""

from .base import (
    BasePolicySourceAdapter,
    DiscoveredPolicyItem,
    FetchedPolicyDocument,
    PolicyAdapterTestResult,
    PolicyAttachmentCandidate,
    PolicyDiscoveryResult,
)
from .fixture import FixturePolicyAdapter
from .generic import GenericPolicySiteAdapter
from .gov_cn import GovCNPolicyAdapter
from .manual import ManualPolicyImportAdapter
from .ndrc import NDRCPolicyAdapter
from .pboc import PBOCPolicyAdapter
from .registry import PolicyAdapterRegistry

__all__ = [
    # Data models
    "PolicyAttachmentCandidate",
    "DiscoveredPolicyItem",
    "FetchedPolicyDocument",
    "PolicyDiscoveryResult",
    "PolicyAdapterTestResult",
    # Base class
    "BasePolicySourceAdapter",
    # Registry
    "PolicyAdapterRegistry",
    # Concrete adapters
    "GovCNPolicyAdapter",
    "PBOCPolicyAdapter",
    "NDRCPolicyAdapter",
    "GenericPolicySiteAdapter",
    "FixturePolicyAdapter",
    "ManualPolicyImportAdapter",
]
