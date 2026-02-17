"""Context and token management for controlling LLM token usage."""

import tiktoken
from typing import List, Dict, Any, Optional, Tuple
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage


class ContextManager:
    """Manages context and token budgets for LLM interactions."""

    def __init__(self, model_name: str = "gpt-4", max_tokens: int = 4096):
        """
        Initialize the context manager.

        Args:
            model_name: The model name for token counting
            max_tokens: Maximum token budget
        """
        self.model_name = model_name
        self.max_tokens = max_tokens

        # Initialize tokenizer
        try:
            self.encoding = tiktoken.encoding_for_model(model_name)
        except KeyError:
            # Fallback to cl100k_base for newer models
            self.encoding = tiktoken.get_encoding("cl100k_base")

    def count_tokens(self, text: str) -> int:
        """
        Count tokens in a text string.

        Args:
            text: The text to count tokens for

        Returns:
            Number of tokens
        """
        return len(self.encoding.encode(text))

    def count_message_tokens(self, message: BaseMessage) -> int:
        """
        Count tokens in a message.

        Args:
            message: The message to count tokens for

        Returns:
            Number of tokens
        """
        # Approximate token count for message metadata
        role_tokens = 4  # Tokens for role specification

        if isinstance(message, SystemMessage):
            content_tokens = self.count_tokens(message.content)
        elif isinstance(message, HumanMessage):
            content_tokens = self.count_tokens(message.content)
        elif isinstance(message, AIMessage):
            content_tokens = self.count_tokens(message.content)
        else:
            content_tokens = self.count_tokens(str(message.content))

        return role_tokens + content_tokens

    def count_messages_tokens(self, messages: List[BaseMessage]) -> int:
        """
        Count total tokens in a list of messages.

        Args:
            messages: List of messages

        Returns:
            Total number of tokens
        """
        total_tokens = 3  # Every message sequence has some overhead
        for message in messages:
            total_tokens += self.count_message_tokens(message)
        return total_tokens

    def check_budget(
        self, messages: List[BaseMessage], max_tokens: Optional[int] = None
    ) -> Tuple[bool, int, int]:
        """
        Check if messages fit within token budget.

        Args:
            messages: List of messages to check
            max_tokens: Override for maximum tokens (uses instance default if None)

        Returns:
            Tuple of (within_budget, current_tokens, max_tokens)
        """
        if max_tokens is None:
            max_tokens = self.max_tokens

        current_tokens = self.count_messages_tokens(messages)
        within_budget = current_tokens <= max_tokens

        return within_budget, current_tokens, max_tokens

    def trim_history(
        self, messages: List[BaseMessage], target_tokens: Optional[int] = None
    ) -> List[BaseMessage]:
        """
        Trim message history to fit within token budget.

        Strategy:
        1. Always keep the system message (if present)
        2. Keep the most recent messages
        3. Summarize or drop older messages if needed

        Args:
            messages: List of messages to trim
            target_tokens: Target token count (uses 80% of max_tokens if None)

        Returns:
            Trimmed list of messages
        """
        if not messages:
            return messages

        if target_tokens is None:
            target_tokens = int(self.max_tokens * 0.8)

        # Check if already within budget
        current_tokens = self.count_messages_tokens(messages)
        if current_tokens <= target_tokens:
            return messages

        # Separate system message from others
        system_messages = [m for m in messages if isinstance(m, SystemMessage)]
        other_messages = [m for m in messages if not isinstance(m, SystemMessage)]

        # Start with system messages
        trimmed_messages = system_messages.copy()
        current_tokens = self.count_messages_tokens(trimmed_messages)

        # Add messages from the end (most recent first)
        for message in reversed(other_messages):
            message_tokens = self.count_message_tokens(message)
            if current_tokens + message_tokens <= target_tokens:
                trimmed_messages.insert(len(system_messages), message)
                current_tokens += message_tokens
            else:
                # We've reached the limit
                break

        # If we dropped messages, add a summary note
        num_dropped = len(other_messages) - (len(trimmed_messages) - len(system_messages))
        if num_dropped > 0:
            summary_msg = HumanMessage(
                content=f"[Note: {num_dropped} older messages were trimmed to fit token budget]"
            )
            trimmed_messages.insert(len(system_messages), summary_msg)

        return trimmed_messages

    def summarize_tool_outputs(self, tool_outputs: List[str], max_length: int = 500) -> str:
        """
        Summarize tool outputs to reduce token usage.

        Args:
            tool_outputs: List of tool output strings
            max_length: Maximum characters per output

        Returns:
            Summarized string
        """
        summarized = []
        for output in tool_outputs:
            if len(output) > max_length:
                summarized.append(output[:max_length] + "... [truncated]")
            else:
                summarized.append(output)

        return "\n".join(summarized)

    def estimate_response_tokens(self, prompt_tokens: int) -> int:
        """
        Estimate how many tokens might be used in the response.

        Args:
            prompt_tokens: Number of tokens in the prompt

        Returns:
            Estimated response tokens
        """
        # Rule of thumb: responses are often 25-50% of the prompt length
        # But we'll be conservative and assume up to 75%
        estimated = int(prompt_tokens * 0.75)

        # Ensure we leave room for the response
        available = self.max_tokens - prompt_tokens
        return min(estimated, available)

    def create_token_report(self, token_usage: Dict[str, int]) -> str:
        """
        Create a formatted report of token usage.

        Args:
            token_usage: Dictionary of token counts by category/agent

        Returns:
            Formatted report string
        """
        report_lines = ["Token Usage Report:"]
        report_lines.append("-" * 40)

        total = token_usage.get("total", 0)
        report_lines.append(f"Total Tokens Used: {total:,}/{self.max_tokens:,}")
        report_lines.append(f"Utilization: {(total/self.max_tokens)*100:.1f}%")
        report_lines.append("")

        # Per-agent breakdown
        if len(token_usage) > 1:
            report_lines.append("Per-Agent Breakdown:")
            for agent, tokens in token_usage.items():
                if agent != "total":
                    percentage = (tokens / total * 100) if total > 0 else 0
                    report_lines.append(f"  {agent}: {tokens:,} ({percentage:.1f}%)")

        return "\n".join(report_lines)