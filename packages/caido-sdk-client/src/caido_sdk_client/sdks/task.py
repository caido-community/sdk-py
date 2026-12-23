"""SDK for the generic task system."""

from __future__ import annotations

import asyncio
import builtins
from collections.abc import AsyncGenerator, AsyncIterator, Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

from caido_sdk_client.errors.all_errors import AllErrors
from caido_sdk_client.errors.misc import OtherUserError
from caido_sdk_client.graphql import GraphQLClient
from caido_sdk_client.graphql.__generated__.schema import (
    CancelTask,
    FinishedTask,
    ReplayTaskMeta,
    TaskMetaBase,
    Tasks,
    TaskStatus,
    WorkflowTaskMeta,
)
from caido_sdk_client.types.replay_session import ReplaySessionKind
from caido_sdk_client.types.strings import Id, IdLike
from caido_sdk_client.types.task import TaskResult
from caido_sdk_client.utils.async_iterable import filter_async_iterable
from caido_sdk_client.utils.errors import handle_graphql_error

if TYPE_CHECKING:
    from caido_sdk_client.sdks.replay_entry import ReplayEntryHttp, ReplayEntrySDK


class TaskSDK:
    """SDK for the generic task system."""

    def __init__(self, graphql: GraphQLClient) -> None:
        self._graphql = graphql

    async def list(self) -> builtins.list[Task]:
        """List all tasks."""
        raw = await self._graphql.query(Tasks.Meta.document)
        result = Tasks.model_validate(raw)
        return [
            Task(self._graphql, task)
            for task in result.tasks
            if isinstance(task, TaskMetaBase)
        ]

    async def cancel(self, id: IdLike) -> None:
        """Cancel a task by ID."""
        await self._graphql.mutation(
            CancelTask.Meta.document,
            variables={"id": str(id)},
        )

    def finished(
        self,
        filter_pred: Callable[[TaskResult], bool] | None = None,
    ) -> AsyncIterator[TaskResult]:
        """Subscribe to finished tasks, optionally yielding those matching the filter."""
        results = self._finished_results()
        if filter_pred is None:
            return results
        return filter_async_iterable(filter_pred, results)

    async def _finished_results(self) -> AsyncIterator[TaskResult]:
        async for event in self._graphql.subscribe(FinishedTask.Meta.document):
            finished = FinishedTask.model_validate(event).finishedTask
            # Tasks of a kind this SDK does not know carry no ID to build a Task from.
            if not isinstance(finished.task, TaskMetaBase):
                continue
            yield TaskResult(
                task=Task(self._graphql, finished.task),
                status=finished.status,
                error={"code": finished.error.code}
                if finished.error is not None
                else None,
            )


class Task:
    """A task."""

    id: Id
    created_at: str

    def __init__(self, graphql: GraphQLClient, data: TaskMetaBase) -> None:
        self._graphql = graphql
        self.id = Id(data.id)
        self.created_at = data.createdAt

    async def cancel(self) -> None:
        """Cancel this task."""
        raw = await self._graphql.mutation(
            CancelTask.Meta.document,
            variables={"id": str(self.id)},
        )
        result = CancelTask.model_validate(raw)
        if result.cancelTask.error is not None:
            handle_graphql_error(cast(AllErrors, result.cancelTask.error))


_RUNNING_CHECK_INTERVAL_MS = 500


@dataclass(frozen=True, slots=True)
class _ReplayTaskOutcome:
    status: TaskStatus
    error: str | None


@dataclass(frozen=True, slots=True)
class _ReplayTaskFinished:
    status: TaskStatus


@dataclass(frozen=True, slots=True)
class _ReplayTaskEnded:
    pass


class ReplayTask(Task):
    """A running replay send."""

    replay_entry_id: Id

    def __init__(
        self,
        graphql: GraphQLClient,
        data: ReplayTaskMeta,
        task_sdk: TaskSDK,
        entry_sdk: ReplayEntrySDK,
    ) -> None:
        super().__init__(graphql, data)
        self.replay_entry_id = Id(data.replayEntry.id)
        self._task_sdk = task_sdk
        self._entry_sdk = entry_sdk
        self._result: asyncio.Future[ReplayEntryHttp] | None = None
        self._outcome: _ReplayTaskOutcome | None = None

    @property
    def status(self) -> TaskStatus | None:
        """How the task ended. None until `wait()` returns."""
        return self._outcome.status if self._outcome is not None else None

    @property
    def error(self) -> str | None:
        """Why the send failed, from its entry. None until `wait()` returns."""
        return self._outcome.error if self._outcome is not None else None

    async def wait(self) -> ReplayEntryHttp:
        """Wait for the task to finish and return its entry."""
        if self._result is None:
            self._result = asyncio.ensure_future(self._wait_for_entry())
        return await self._result

    async def _wait_for_entry(self) -> ReplayEntryHttp:
        finished = self._graphql.subscribe(FinishedTask.Meta.document)
        try:
            end = await self._wait_for_end(finished)
        finally:
            if isinstance(finished, AsyncGenerator):
                await finished.aclose()

        entry = await self._entry_sdk.get(self.replay_entry_id, ReplaySessionKind.HTTP)
        if entry is None:
            raise OtherUserError("INTERNAL", "Replay entry not found")
        self._outcome = _ReplayTaskOutcome(
            status=end.status
            if isinstance(end, _ReplayTaskFinished)
            else _to_task_status(entry),
            error=entry.error,
        )
        return entry

    # A patch until Caido can subscribe to one task and report how a finished
    # task ended: the finished event is missed when the task ends before Caido
    # registers the subscription, so the running tasks are checked too.
    async def _wait_for_end(
        self, finished: AsyncIterator[dict[str, object]]
    ) -> _ReplayTaskFinished | _ReplayTaskEnded:
        next_event = asyncio.ensure_future(anext(finished))
        try:
            while await self._is_running():
                done, _ = await asyncio.wait(
                    {next_event}, timeout=_RUNNING_CHECK_INTERVAL_MS / 1000
                )
                if len(done) == 0:
                    continue
                try:
                    event = next_event.result()
                except StopAsyncIteration:
                    raise OtherUserError(
                        "INTERNAL",
                        "Replay task subscription ended without finished event",
                    ) from None
                payload = FinishedTask.model_validate(event).finishedTask
                if (
                    isinstance(payload.task, TaskMetaBase)
                    and payload.task.id == self.id
                ):
                    return _ReplayTaskFinished(status=payload.status)
                next_event = asyncio.ensure_future(anext(finished))
            return _ReplayTaskEnded()
        finally:
            next_event.cancel()
            await asyncio.gather(next_event, return_exceptions=True)

    async def _is_running(self) -> bool:
        tasks = await self._task_sdk.list()
        return any(task.id == self.id for task in tasks)


def _to_task_status(entry: ReplayEntryHttp) -> TaskStatus:
    if entry.error is not None:
        return TaskStatus.ERROR
    return TaskStatus.DONE if entry.response is not None else TaskStatus.CANCELLED


class WorkflowTask(Task):
    """A workflow task."""

    workflow_id: Id

    def __init__(self, graphql: GraphQLClient, data: WorkflowTaskMeta) -> None:
        super().__init__(graphql, data)
        self.workflow_id = Id(data.workflow.id)
