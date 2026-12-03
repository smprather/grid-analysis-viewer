"""Remote control over the IR-drop viewer reference implementation.

Expose every operator-visible aspect of the running viewer -- run loading,
view, selection, evaluation, verdict, hotspots, canvas state, and grabs -- as
plain Python methods over an optional JSON/HTTP server for AI agents.
"""

from .api import RemoteControl

__all__ = ["RemoteControl"]
