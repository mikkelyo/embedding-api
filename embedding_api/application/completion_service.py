"""Use case: answer a caller's prompt with a language model."""

from __future__ import annotations

import time
from logging import Logger

from embedding_api.application.ports.completion_port import CompletionPort
from embedding_api.application.ports.current_user_port import CurrentUserPort
from embedding_api.application.ports.metrics_port import MetricsPort
from embedding_api.constants.static_messages import StaticMessages
from embedding_api.domain.conversation.completion_result import CompletionResult
from embedding_api.domain.conversation.message import Message
from embedding_api.domain.enums.message_role import MessageRole
from embedding_api.domain.exceptions.validation_exception import ValidationException


class CompletionService:
    """Turns a caller's prompt into an answer from the language model."""

    def __init__(
        self,
        *,
        logger: Logger,
        completion: CompletionPort,
        current_user: CurrentUserPort,
        metrics: MetricsPort,
        system_prompt: str,
    ) -> None:
        self._logger = logger
        self._completion = completion
        self._current_user = current_user
        self._metrics = metrics
        self._system_prompt = system_prompt

    async def complete(self, *, prompt: str) -> CompletionResult:
        """Answer ``prompt`` on behalf of the current caller."""
        if not prompt.strip():
            raise ValidationException(
                detail=StaticMessages.EMPTY_PROMPT, field="Prompt"
            )

        user = self._current_user.get_current_user()
        self._metrics.increment(name="completion.requested")
        started = time.perf_counter()

        answer = await self._completion.complete(
            messages=[Message(role=MessageRole.USER, content=prompt)],
            system=self._system_prompt,
        )

        self._metrics.record_duration(
            name="completion.duration", seconds=time.perf_counter() - started
        )
        self._logger.info("Completed a prompt for user %s.", user.user_id)
        return CompletionResult(answer=answer, requested_by=user.user_id)
