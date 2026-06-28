"""Pytest configuration with Hypothesis profiles (TEST-05)."""

import os

from hypothesis import Phase, settings

# CI profile: thorough testing with 100 examples per property
settings.register_profile(
    "ci",
    max_examples=100,
    phases=[Phase.explicit, Phase.reuse, Phase.generate, Phase.shrink],
)

# Dev profile: fast feedback with 10 examples
settings.register_profile(
    "dev",
    max_examples=10,
    phases=[Phase.explicit, Phase.reuse, Phase.generate, Phase.shrink],
)

# Load profile from environment variable (default: dev)
settings.load_profile(os.getenv("HYPOTHESIS_PROFILE", "dev"))
