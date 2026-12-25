"""Cấu hình chung: Hypothesis chạy tất định (derandomize) để kết quả tái lập được (R4)."""

from __future__ import annotations

import warnings

from hypothesis import HealthCheck, settings

settings.register_profile(
    "passaudit",
    derandomize=True,
    deadline=None,
    max_examples=120,
    suppress_health_check=[HealthCheck.too_slow],
)
settings.load_profile("passaudit")

warnings.filterwarnings("ignore", message=".*httpx.*", category=DeprecationWarning)
