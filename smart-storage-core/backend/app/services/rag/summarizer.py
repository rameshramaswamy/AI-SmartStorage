from typing import List, Dict
from app.services.llm.client import llm_client
import logging

logger = logging.getLogger(__name__)

SUMMARY_PROMPT = """
Progressively summarize the lines of conversation provided, adding to the previous summary returning a new summary.

EXAMPLE
Current summary: The user asked about the login API. The AI explained OAuth2 flows.
New lines:
User: What about the token expiry?
AI: Access tokens expire in 1 hour. Refresh tokens last 30 days.

New summary: The user asked about login API and token expiry. The AI explained OAuth2 flows and stated access tokens last 1 hour while refresh tokens last 30 days.
END EXAMPLE

Current summary: {current_summary}
New lines:
{new_lines}

New summary:
"""

class ConversationSummarizer:
    async def summarize(self, current_summary: str, new_messages: List[Dict[str, str]]) -> str:
        """
        Compresses new messages into the existing summary.
        """
        if not new_messages:
            return current_summary

        # Format new lines
        new_lines_str = "\n".join([f"{m['role'].capitalize()}: {m['content']}" for m in new_messages])
        
        # Build Prompt
        prompt = SUMMARY_PROMPT.format(
            current_summary=current_summary or "No previous summary.",
            new_lines=new_lines_str
        )

        try:
            # Call LLM (Non-streaming)
            # We use a lower temperature for consistent summarization
            messages = [{"role": "user", "content": prompt}]
            new_summary = await llm_client.generate(messages, temperature=0.0)
            return new_summary.strip()
        except Exception as e:
            logger.error(f"Summarization failed: {e}")
            return current_summary

summarizer_service = ConversationSummarizer()