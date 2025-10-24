"""
Data ingestion module for Wikipedia API integration
"""

from .wikipedia_client import WikipediaClient
from .stream_processor import StreamProcessor

__all__ = ['WikipediaClient', 'StreamProcessor']
