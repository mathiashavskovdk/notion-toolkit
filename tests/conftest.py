"""
Global test configuration.

Patches streamlit into sys.modules before any project code is imported so that
@st.cache_resource and @st.cache_data decorators become no-ops during tests.
This lets us call the underlying functions directly without Streamlit's caching
or session-state infrastructure.
"""
import sys
from unittest.mock import MagicMock


def _noop_cache_resource(f):
    """Pass-through replacement for @st.cache_resource."""
    return f


def _noop_cache_data(**_kwargs):
    """Pass-through replacement for @st.cache_data(...)."""
    return lambda f: f


_st_mock = MagicMock()
_st_mock.cache_resource = _noop_cache_resource
_st_mock.cache_data = _noop_cache_data

sys.modules["streamlit"] = _st_mock
