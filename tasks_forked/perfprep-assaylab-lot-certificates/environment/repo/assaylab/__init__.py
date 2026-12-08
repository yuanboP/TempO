"""assaylab -- bench-top assay orchestration for the reference lab."""

from .config import LabConfig, MethodLimits
from .samples import Sample
from .instrument import Analyzer, Reading
from .bench import Bench
from .entry import assay
from .panels import run_panel, replicate_study, screen_series
from .certificates import CertificateRow, LotCertificate, build_row, classify, summarize

__all__ = [
    "LabConfig",
    "MethodLimits",
    "Sample",
    "Analyzer",
    "Reading",
    "Bench",
    "assay",
    "run_panel",
    "replicate_study",
    "screen_series",
    "CertificateRow",
    "LotCertificate",
    "build_row",
    "classify",
    "summarize",
]
