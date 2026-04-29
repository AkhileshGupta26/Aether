"""
Mock LLM Chat module for development/testing.
This is a placeholder that allows the application to start without the real Emergent platform integration.
To enable full Emergent platform functionality, install the real emergentintegrations package.
"""

from typing import Any


class UserMessage:
    """Mock UserMessage class."""
    def __init__(self, text: str):
        self.text = text


class LlmChat:
    """Mock LlmChat class for development."""
    
    def __init__(self, api_key: str, session_id: str, system_message: str):
        self.api_key = api_key
        self.session_id = session_id
        self.system_message = system_message
        self.provider = None
        self.model = None
        print(f"WARNING: Using mock LlmChat. Install real emergentintegrations package for Emergent platform integration.")
    
    def with_model(self, provider: str, model: str):
        """Mock with_model method."""
        self.provider = provider
        self.model = model
        print(f"WARNING: Mock LlmChat configured for provider={provider}, model={model}")
        return self
    
    async def send_message(self, message: UserMessage) -> str:
        """Mock send_message method."""
        mock_response = f"Mock response from {self.provider}: {message.text[:50]}... (Install real emergentintegrations package for actual Emergent platform integration)"
        print(f"WARNING: Returning mock LLM response. Install real emergentintegrations package for actual Emergent platform integration.")
        return mock_response
