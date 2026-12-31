"""
biodome
=======

Controlled environments.

   Copyright 2018 Caleb Hattingh

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.

"""
from __future__ import annotations
import ast
import contextlib
import errno
import functools
import logging
import os
from collections import UserDict
from importlib.metadata import PackageNotFoundError, version as _pkg_version
import typing


if typing.TYPE_CHECKING:  # pragma: no cover
    from typing import Callable, TypeVar, ParamSpec

    T = TypeVar('T', str, bytes, list, dict, int, float, set, bool, tuple)
    P = ParamSpec('P')


try:
    __version__ = _pkg_version("biodome")
except PackageNotFoundError:  # pragma: no cover
    __version__ = "0.0.0+unknown"
logger = logging.getLogger(__name__)


@typing.overload
def biodome(name: str, *, strict: bool = False) -> str|None: ...  # pragma: no cover
@typing.overload
def biodome(name: str, default: None, *, strict: bool = False) -> str|None: ...  # pragma: no cover
@typing.overload
def biodome(name: str, *, cast: None, strict: bool = False) -> str|None: ...  # pragma: no cover
@typing.overload
def biodome(name: str, default: T, *, strict: bool = False) -> T: ...  # pragma: no cover
@typing.overload
def biodome(name: str, *, cast: Callable[[str|None], T], strict: bool = False) -> T: ...  # pragma: no cover
# Finally, the full sig to work with callers that provide everything
@typing.overload
def biodome(name: str, default: T|None = None, *, cast: None|Callable[[str|None], T] = None, strict: bool = False) -> T|str|None: ...  # pragma: no cover
def biodome(name, default=None, *, cast=None, strict=False):
    """Read an environment variable, converting it to the default's type.

    By default, a missing variable returns ``default`` (or ``None``) and a
    value that cannot be converted falls back to ``default`` after logging an
    error.

    :param name: Environment variable name.
    :param default: Value returned for a missing variable, and the value
        whose type is used for conversion. If both ``default`` and ``cast``
        are omitted, the raw string is returned (or ``None`` when missing).
    :param cast: Callable used instead of the default's type. If supplied,
        ``default`` must be ``None``.
    :param strict: If true, raise instead of falling back. A missing variable
        raises ``KeyError(name)``. A conversion failure re-raises the original
        exception from the type or ``cast`` callable; a container literal of
        the wrong type raises ``ValueError``. Defaults to false.
    """
    raw_value = os.environ.get(name)
    if default is None and cast is None:
        if raw_value is None and strict:
            raise KeyError(name)
        return raw_value

    if default is not None and cast is not None:
        raise ValueError("Either default or cast must be provided, not both.")

    if raw_value is None:
        if strict:
            raise KeyError(name)
        if default is None and cast is not None:
            return cast(raw_value)
        else:
            return default

    raw_value = raw_value.strip()

    # Use the same type as default as the cast
    type_ = cast or type(default)

    if bool in (cast, type_):
        return raw_value.lower() in (
            "1",
            "y",
            "yes",
            "on",
            "active",
            "activated",
            "enabled",
            "true",
            "t",
            "ok",
            "yeah",
        )

    try:
        if type_ is bytes:
            return raw_value.encode('utf-8')
        if type_ in (dict, list, set, tuple):
            raw_value = ast.literal_eval(raw_value)
            if type(raw_value) != type_:
                if strict:
                    raise ValueError(
                        f'Env var {name}: expected {type_}, got {type(raw_value)}.'
                    )
                return default
            return raw_value or default
        return type_(raw_value)
    except:
        if strict:
            raise
        logger.error(
            'Env var %s: cast "%s" to type %s failed. The default will be used.',
            name,
            raw_value,
            str(type_),
        )
        return default


class _Environ(UserDict):
    def __init__(self):
        self.data = os.environ

    @typing.overload
    def get(self, key: str, *, strict: bool = False) -> str|None: ...  # pragma: no cover
    @typing.overload
    def get(self, key: str, default: None, *, strict: bool = False) -> str|None: ...  # pragma: no cover
    @typing.overload
    def get(self, key: str, *, cast: None, strict: bool = False) -> str|None: ...  # pragma: no cover
    @typing.overload
    def get(self, key: str, default: T, *, strict: bool = False) -> T: ...  # pragma: no cover
    @typing.overload
    def get(self, key: str, *, cast: Callable[[str|None], T], strict: bool = False) -> T: ...  # pragma: no cover
    @typing.overload
    def get(self, key: str, default: T|None = None, *, cast: None|Callable[[str|None], T] = None, strict: bool = False) -> T|str|None: ...  # pragma: no cover
    def get(self, key, default=None, *, cast=None, strict=False) -> T|str|None:
        return biodome(key, default, cast=cast, strict=strict)

    @typing.overload
    def get_callable(self, key: str, *, strict: bool = False) -> Callable[[], str|None]: ...  # pragma: no cover
    @typing.overload
    def get_callable(self, key: str, default: None, *, strict: bool = False) -> Callable[[], str|None]: ...  # pragma: no cover
    @typing.overload
    def get_callable(self, key: str, *, cast: None, strict: bool = False) -> Callable[[], str|None]: ...  # pragma: no cover
    @typing.overload
    def get_callable(self, key: str, default: T, *, strict: bool = False) -> Callable[[], T]: ...  # pragma: no cover
    @typing.overload
    def get_callable(self, key: str, *, cast: Callable[[str|None], T], strict: bool = False) -> Callable[[], T]: ...  # pragma: no cover
    # Finally, the full sig to work with callers that provide everything
    @typing.overload
    def get_callable(self, key: str, default: T|None = None, *, cast: None|Callable[[str|None], T] = None, strict: bool = False) -> Callable[[], T|str|None]: ...  # pragma: no cover
    def get_callable(self, key, default=None, cast=None, *, strict=False) -> Callable[[], T|str|None]:
        """Return a zero-argument callable that reads the env var on each call.

        The callable has the same default, cast and strict semantics as
        ``get``. A missing variable is only evaluated when the callable is
        invoked, not when it is created.
        """
        return functools.partial(self.get, key, default=default, cast=cast, strict=strict)

    def __setitem__(self, key, value):
        os.environ[key] = str(value)


environ = _Environ()


@contextlib.contextmanager
def env_change(name, value):
    """Context manager to temporarily change the value of an env var."""
    # TODO: move this upstream to the biodome package
    if name in environ:
        old = environ[name]

        def reset():
            environ[name] = old

    else:

        def reset():
            del environ[name]

    try:
        environ[name] = value
        yield
    finally:
        reset()


def load_env_file(path, raises=False):
    # type: (str, bool) -> None
    """
    Load an file which specifies the values of environment variables. An
    example:

        # This sets the log level for all the loggers in the program
        LOGGER_LEVEL=info

        # Hourly backups are stored at this path and named with a timestamp.
        BACKUP_PATH=/data/backups/

        # The number of times to retry outgoing HTTP requests if the status
        # code is > 500
        RETRY_TIME=5


    The name of the environment variable must be on the left and the value
    on the right. Each variable must be on its own line. Lines starting with
    a # are considered comments and are ignored.

    :raises - If true, this method with raise if there is no file at the
        specified path. If false, the method will return having done nothing.
    """
    try:
        with open(path) as f:
            for line in f:  # pragma: no branch
                line = line.strip()
                if not line or line[0] == "#":
                    continue
                name, _, value = line.partition("=")
                name = name.strip()
                value = value.strip()
                environ[name] = value
    except IOError as e:
        # Python 3 raises a FileNotFound and python 2 an IOError. So we can
        # check the error number to see if it was a missing file.
        if e.errno != errno.ENOENT or raises:
            raise
