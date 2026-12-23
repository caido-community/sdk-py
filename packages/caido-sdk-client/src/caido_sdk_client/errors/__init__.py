"""Error types for the Caido SDK client."""

from caido_sdk_client.errors.ai import AIUserError
from caido_sdk_client.errors.all_errors import AllErrors
from caido_sdk_client.errors.auth import TokenRefreshError
from caido_sdk_client.errors.authorization import (
    AuthorizationUserError,
    PermissionDeniedUserError,
)
from caido_sdk_client.errors.base import BaseError
from caido_sdk_client.errors.certificate import CertificateUserError
from caido_sdk_client.errors.cloud import CloudUserError
from caido_sdk_client.errors.form import (
    AliasTakenUserError,
    InvalidGlobTermsUserError,
    NameTakenUserError,
)
from caido_sdk_client.errors.from_error import from_error
from caido_sdk_client.errors.graphql import (
    NetworkUserError,
    NoDataUserError,
    OperationUserError,
)
from caido_sdk_client.errors.health import (
    InstanceNotReadyError,
    UnsupportedVersionError,
)
from caido_sdk_client.errors.misc import (
    InvalidInputError,
    NotFoundUserError,
    OtherUserError,
    RankUserError,
    ReadOnlyUserError,
)
from caido_sdk_client.errors.plugin import (
    PluginFunctionCallError,
    PluginUserError,
    StoreUserError,
)
from caido_sdk_client.errors.project import ProjectUserError
from caido_sdk_client.errors.rest import RestRequestError
from caido_sdk_client.errors.sdk import (
    NoViewerInResponseError,
    UnsupportedViewerTypeError,
)
from caido_sdk_client.errors.tasks import TaskInProgressUserError
from caido_sdk_client.errors.version import NewerVersionUserError
from caido_sdk_client.errors.workflow import WorkflowUserError

__all__ = [
    "AIUserError",
    "AllErrors",
    "AliasTakenUserError",
    "AuthorizationUserError",
    "BaseError",
    "CertificateUserError",
    "CloudUserError",
    "InstanceNotReadyError",
    "InvalidInputError",
    "InvalidGlobTermsUserError",
    "NameTakenUserError",
    "NetworkUserError",
    "NoDataUserError",
    "NotFoundUserError",
    "OperationUserError",
    "OtherUserError",
    "PermissionDeniedUserError",
    "PluginFunctionCallError",
    "PluginUserError",
    "ProjectUserError",
    "RankUserError",
    "ReadOnlyUserError",
    "RestRequestError",
    "StoreUserError",
    "TaskInProgressUserError",
    "TokenRefreshError",
    "WorkflowUserError",
    "NewerVersionUserError",
    "NoViewerInResponseError",
    "UnsupportedVersionError",
    "UnsupportedViewerTypeError",
    "from_error",
]
