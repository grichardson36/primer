"""Attractor: DOT-based AI pipeline runner with unified LLM client and coding agent loop."""
from attractor.llm.client import Client
from attractor.agent.session import Session
from attractor.pipeline.engine import PipelineEngine

__version__ = "0.1.0"
__all__ = ["Client", "Session", "PipelineEngine"]
