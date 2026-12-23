"""Union type for all GraphQL user errors."""

from __future__ import annotations

from typing import Union

from caido_sdk_client.graphql.__generated__.schema import (
    AIUserErrorFull,
    AliasTakenUserErrorFull,
    CertificateUserErrorFull,
    CloudUserErrorFull,
    InvalidGlobTermsUserErrorFull,
    NameTakenUserErrorFull,
    NewerVersionUserErrorFull,
    OtherUserErrorFull,
    PermissionDeniedUserErrorFull,
    PluginUserErrorFull,
    ProjectUserErrorFull,
    RankUserErrorFull,
    ReadOnlyUserErrorFull,
    StoreUserErrorFull,
    TaskInProgressUserErrorFull,
    UnknownIdUserErrorFull,
    WorkflowUserErrorFull,
)

AllErrors = Union[
    UnknownIdUserErrorFull,
    AliasTakenUserErrorFull,
    CertificateUserErrorFull,
    InvalidGlobTermsUserErrorFull,
    PermissionDeniedUserErrorFull,
    NameTakenUserErrorFull,
    ProjectUserErrorFull,
    ReadOnlyUserErrorFull,
    OtherUserErrorFull,
    NewerVersionUserErrorFull,
    CloudUserErrorFull,
    PluginUserErrorFull,
    StoreUserErrorFull,
    RankUserErrorFull,
    TaskInProgressUserErrorFull,
    WorkflowUserErrorFull,
    AIUserErrorFull,
]
