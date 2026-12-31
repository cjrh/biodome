import logging
import os
import sys

from copy import deepcopy
from uuid import uuid4

import pytest
import biodome


PY2 = sys.version_info < (3, 0)


def test_missing():
    assert biodome.biodome('BLAH') is None


def test_missing_default():
    assert biodome.biodome('BLAH', None) is None


@pytest.mark.parametrize('name,default,setting,result', [
    ('X', 2, '123', 123),
    ('X', '2', '123', '123'),
    ('X', True, '123', False),
    ('X', True, '', False),
    ('X', True, '0', False),
    ('X', True, 't', True),
    ('X', True, '1', True),
    ('X', True, 'y', True),
    ('X', True, 'yes', True),
    ('X', True, 'YES', True),
    ('X', True, 'Yes', True),
    ('X', True, 'Y', True),
    ('X', True, 'True', True),
    ('X', True, 'true', True),
    ('X', True, 'TRUE', True),
    ('X', True, 'on', True),
    ('X', True, 'On', True),
    ('X', True, 'ON', True),
    ('X', True, 'active', True),
    ('X', True, 'ACTIVE', True),
    ('X', True, 'Active', True),
    ('X', False, 'y', True),
    ('X', False, 'yes', True),
    ('X', False, 'YES', True),
    ('X', False, 'Yes', True),
    ('X', False, 'Y', True),
    ('X', False, 'True', True),
    ('X', False, 'true', True),
    ('X', False, 'TRUE', True),
    ('X', False, 'on', True),
    ('X', False, 'On', True),
    ('X', False, 'ON', True),
    ('X', False, 'active', True),
    ('X', False, 'ACTIVE', True),
    ('X', False, 'Active', True),

    ('X', False, 'yas', False),
    ('X', False, 'blah', False),
    ('X', False, '123', False),
    ('X', False, '____', False),
    ('X', False, 'heyy', False),

    ('X', 123, 'heyy', 123),
    ('X', -123, '-123', -123),
    ('X', 0, '0', 0),

    ('X', 0.1, '0', 0),
    ('X', 0.1, '1.2', 1.2),
    ('X', -0.1, '-1.2', -1.2),
    ('X', 1, '1.0', 1),

    ('X', 'heya', 'blah', 'blah'),
    ('X', b'fallback', '  café  ', b'caf\xc3\xa9'),
    ('X', b'fallback', '', b''),

    ('X', {}, '{"a": 1}', dict(a=1)),
    ('X', {}, '{"a": "blah", "b": "bleh"}', dict(a='blah', b='bleh')),

    ('X', [], '[1, 2, 3]', [1, 2, 3]),
    ('X', [], '[]', []),
    ('X', [], '[', []),
    ('X', [], '[blah]', []),
    ('X', [], '["blah"]', ['blah']),

    ('X', (1, 2), 'blah', (1, 2)),
    ('X', (), 'blah', ()),
    ('X', (), '(1, 2)', (1, 2)),
    ('X', (), '(1,2)', (1, 2)),
    ('X', (), '(   1   ,   2   )', (1, 2)),
    ('X', (), '(1)', ()),
    ('X', (), '(1,)', (1,)),

    ('X', '0', '1.053', '1.053'),
])
def test_param_set(name, default, setting, result):
    os.environ[name] = str(setting)
    assert biodome.biodome(name, default) == result


@pytest.mark.skipif(PY2, reason="requires Python 3+")
@pytest.mark.parametrize('name,default,setting,result', [
    ('X', {1, 2, 3}, '{1, 2}', {1, 2}),
    ('X', {1, 2, 3}, '{"1":2}', {1, 2, 3}),
])
def test_param(name, default, setting, result):
    """ast.literal_eval is only supported in Python 3"""
    os.environ[name] = str(setting)
    assert biodome.biodome(name, default) == result


@pytest.mark.parametrize('name,cast,setting,result', [
    ('X', bool, 'blah', False),
    ('X', bool, '1', True),
    ('X', bool, '0', False),
    ('X', bool, 'True', True),
    ('X', bool, 'False', False),
    ('X', bool, 'true', True),
    ('X', bool, 'false', False),

    ('X', float, 'blah', None),
    ('X', float, '1', 1.0),
    ('X', float, '1', 1),
    ('X', float, '1e-17', 1e-17),

    ('X', int, 'blah', None),
    ('X', int, '1', 1),
    ('X', int, '1.0', None),

    ('X', str, '1.0', '1.0'),
    ('X', str, '1', '1'),
    ('X', bytes, 'hello', b'hello'),

    ('X', list, '1', None),
    ('X', list, '[1]', [1]),

    ('X', dict, '{"a": 123}', dict(a=123)),
])
def test_cast(name, cast, setting, result):
    os.environ[name] = str(setting)
    assert biodome.biodome(name, cast=cast) == result


@pytest.mark.skipif(PY2, reason="requires Python 3+")
@pytest.mark.parametrize('name,cast,setting,result', [
    ('X', set, '{2}', {2}),
])
def test_cast_set(name, cast, setting, result):
    os.environ[name] = str(setting)
    assert biodome.biodome(name, cast=cast) == result


@pytest.mark.parametrize('name,default,setting,result', [
    ('X', [], 'list(1,2,3)', [1, 2, 3]),
    ('X', set(), 'set([2])', {2}),
    ('X', {}, 'dict(a=1)', {"a": 1}),
])
def test_noeval(name, default, setting, result):
    """Verify that no code evaluation occurs"""
    os.environ[name] = str(setting)
    assert biodome.biodome(name, default=default) != result
    assert biodome.biodome(name, default=default) == default


def test_environ_set():
    assert 'blah' not in os.environ
    biodome.environ['blah'] = '123'
    assert 'blah' in os.environ
    assert os.environ.get('blah') == '123'
    del biodome.environ['blah']
    assert 'blah' not in os.environ


def test_environ_int():
    assert not os.environ.get('blah')
    biodome.environ['blah'] = 123

    # Both ways work
    assert os.environ['blah'] == '123'
    assert biodome.environ['blah'] == '123'

    # NOTE: we get an int out because the default is type int
    assert biodome.environ.get('blah', default=0) == 123

    del biodome.environ['blah']
    assert 'blah' not in os.environ


def test_environ_types():
    assert not os.environ.get('blah')
    biodome.environ['blah'] = dict(a=[1, 2, 3])

    rep = "{'a': [1, 2, 3]}"

    # Both ways work - old and new
    assert os.environ['blah'] == rep
    assert biodome.environ['blah'] == rep

    # NOTE: we get an int out because the default is type int
    assert biodome.environ.get('blah', default={}) == dict(a=[1, 2, 3])

    del biodome.environ['blah']
    assert 'blah' not in os.environ


def test_callable():
    assert not os.environ.get('MY_SETTING')
    biodome.environ['MY_SETTING'] = dict(a=[1, 2, 3])
    MY_SETTING = biodome.environ.get_callable('MY_SETTING', {})
    assert MY_SETTING() == dict(a=[1, 2, 3])


def test_callable_int():
    os.environ['MY_SETTING2'] = '5'
    MY_SETTING2 = biodome.environ.get('MY_SETTING2')
    assert MY_SETTING2 == '5'


def test_env_changer_new():
    assert 'BLAH' not in biodome.environ

    with biodome.env_change('BLAH', 123):
        assert biodome.environ.get('BLAH', 0) == 123

    assert 'BLAH' not in biodome.environ


def test_env_changer_existing():
    biodome.environ['BLAH'] = 456

    with biodome.env_change('BLAH', 123):
        assert biodome.environ.get('BLAH', 0) == 123

    assert biodome.environ.get('BLAH', 0) == 456
    del biodome.environ['BLAH']


def test_loading_file(tmpdir):
    p = tmpdir.join(str(uuid4()) + '.env')
    p.write_text(u'# This is a comment\nX_SET=123', 'utf8')
    expected = deepcopy(biodome.environ.data)
    expected['X_SET'] = '123'

    biodome.load_env_file(str(p))
    actual = biodome.environ.data
    assert actual == expected
    assert biodome.environ.get('X_SET', 1) == 123


def test_loading_empty_file(tmpdir):
    p = tmpdir.join(str(uuid4()) + '.env')
    p.write('')
    expected = deepcopy(biodome.environ.data)

    biodome.load_env_file(str(p))
    actual = biodome.environ.data
    assert actual == expected


def test_loading_missing_file(tmpdir):
    p = str(tmpdir) + str(uuid4()) + '.env'
    before = deepcopy(biodome.environ.data)
    biodome.load_env_file(str(p))
    assert biodome.environ.data == before


def test_loading_missing_file_raises(tmpdir):
    p = str(tmpdir) + str(uuid4()) + '.env'
    before = deepcopy(biodome.environ.data)
    with pytest.raises(IOError):
        biodome.load_env_file(str(p), raises=True)
    assert biodome.environ.data == before


def test_incompatible_arguments():
    with pytest.raises(ValueError):
        x = biodome.environ.get('ABC', default=1, cast=bool)


def test_cast_missing():
    x = biodome.environ.get('MISSING', cast=lambda value: 0 if value is None else int(value))
    assert x == 0


def test_default_missing():
    x = biodome.environ.get('MISSING', default=123)
    assert x == 123


def test_missing_bytes_default(monkeypatch):
    monkeypatch.delenv('MISSING', raising=False)
    assert biodome.environ.get('MISSING', b'\xff') == b'\xff'


@pytest.mark.parametrize(
    'get_value',
    [
        lambda: biodome.biodome('STRICT_MISSING', strict=True),
        lambda: biodome.biodome('STRICT_MISSING', 123, strict=True),
        lambda: biodome.environ.get('STRICT_MISSING', strict=True),
        lambda: biodome.environ.get('STRICT_MISSING', 123, strict=True),
    ],
    ids=['function-no-default', 'function-default', 'get-no-default', 'get-default'],
)
def test_strict_missing_raises_keyerror(get_value, monkeypatch):
    monkeypatch.delenv('STRICT_MISSING', raising=False)
    with pytest.raises(KeyError) as excinfo:
        get_value()
    assert excinfo.value.args == ('STRICT_MISSING',)


def test_strict_missing_does_not_call_cast(monkeypatch):
    monkeypatch.delenv('STRICT_MISSING', raising=False)
    calls = []

    def cast(value):
        calls.append(value)
        return 0

    with pytest.raises(KeyError):
        biodome.environ.get('STRICT_MISSING', cast=cast, strict=True)
    assert calls == []


def test_strict_missing_still_rejects_default_and_cast(monkeypatch):
    monkeypatch.delenv('STRICT_MISSING', raising=False)
    with pytest.raises(ValueError, match='Either default or cast'):
        biodome.environ.get('STRICT_MISSING', default=1, cast=int, strict=True)


def test_non_strict_missing_returns_default(monkeypatch):
    monkeypatch.delenv('STRICT_OPTIONAL', raising=False)
    assert biodome.environ.get('STRICT_OPTIONAL') is None
    assert biodome.environ.get('STRICT_OPTIONAL', 123) == 123
    assert biodome.environ.get('STRICT_OPTIONAL', 123, strict=False) == 123


def test_strict_empty_string_is_set(monkeypatch):
    monkeypatch.setenv('STRICT_EMPTY', '')
    assert biodome.environ.get('STRICT_EMPTY', 'fallback', strict=True) == ''
    assert biodome.environ.get('STRICT_EMPTY', b'fallback', strict=True) == b''
    assert biodome.environ.get(
        'STRICT_EMPTY', cast=lambda value: f'cast:{value}', strict=True
    ) == 'cast:'
    # The variable exists, but an empty string is still not a valid int.
    with pytest.raises(ValueError):
        biodome.environ.get('STRICT_EMPTY', 10, strict=True)


@pytest.mark.parametrize('default, setting', [
    (10, 'not-an-int'),
    (1.5, 'not-a-float'),
    ([], '['),
])
def test_strict_inferred_conversion_failure_raises(monkeypatch, default, setting):
    monkeypatch.setenv('STRICT_BAD', setting)
    with pytest.raises((ValueError, SyntaxError)):
        biodome.environ.get('STRICT_BAD', default, strict=True)


def test_strict_custom_cast_failure_preserves_exception_chain(monkeypatch):
    def convert(value):
        try:
            return int(value)
        except ValueError as exc:
            raise RuntimeError('custom conversion failed') from exc

    monkeypatch.setenv('STRICT_BAD', 'oops')
    with pytest.raises(RuntimeError, match='custom conversion failed') as excinfo:
        biodome.environ.get('STRICT_BAD', cast=convert, strict=True)
    assert isinstance(excinfo.value.__cause__, ValueError)


def test_strict_custom_cast_success(monkeypatch):
    monkeypatch.setenv('STRICT_VALUE', '21')
    assert biodome.environ.get(
        'STRICT_VALUE', cast=lambda value: int(value) * 2, strict=True
    ) == 42


def test_non_strict_conversion_failure_logs_and_returns_default(monkeypatch, caplog):
    monkeypatch.setenv('STRICT_BAD', 'not-an-int')
    with caplog.at_level(logging.ERROR, logger='biodome'):
        assert biodome.environ.get('STRICT_BAD', 10) == 10
        assert biodome.environ.get('STRICT_BAD', 10, strict=False) == 10
    assert len(caplog.records) == 2
    assert 'STRICT_BAD' in caplog.text
    assert 'The default will be used.' in caplog.text


@pytest.mark.parametrize('default, setting, actual_type', [
    ((), '(1)', int),
    (set(), '{"1": 2}', dict),
    ([], '{"a": 1}', dict),
    ({}, '[1, 2]', list),
])
def test_strict_container_type_mismatch_raises(monkeypatch, default, setting, actual_type):
    monkeypatch.setenv('STRICT_CONTAINER', setting)
    with pytest.raises(ValueError) as excinfo:
        biodome.environ.get('STRICT_CONTAINER', default, strict=True)
    message = str(excinfo.value)
    assert 'STRICT_CONTAINER' in message
    assert f'expected {type(default)}' in message
    assert f'got {actual_type}' in message


def test_strict_success_keeps_results(monkeypatch):
    monkeypatch.setenv('STRICT_INT', '123')
    assert biodome.environ.get('STRICT_INT', 2, strict=True) == 123
    monkeypatch.setenv('STRICT_RAW', 'hello')
    assert biodome.environ.get('STRICT_RAW', strict=True) == 'hello'
    monkeypatch.setenv('STRICT_LIST', '[1, 2]')
    assert biodome.environ.get('STRICT_LIST', [], strict=True) == [1, 2]
    # Bool conversion never fails: unknown values still mean False.
    monkeypatch.setenv('STRICT_BOOL', 'not-a-known-true-value')
    assert biodome.environ.get('STRICT_BOOL', True, strict=True) is False


def test_strict_get_callable_is_lazy(monkeypatch):
    monkeypatch.delenv('STRICT_LATE', raising=False)
    get_value = biodome.environ.get_callable('STRICT_LATE', 10, strict=True)
    with pytest.raises(KeyError):
        get_value()
    monkeypatch.setenv('STRICT_LATE', '42')
    assert get_value() == 42


def test_strict_get_callable_errors_and_custom_cast(monkeypatch):
    monkeypatch.setenv('STRICT_LATE', 'not-an-int')
    get_value = biodome.environ.get_callable('STRICT_LATE', 10, strict=True)
    with pytest.raises(ValueError):
        get_value()
    get_value = biodome.environ.get_callable(
        'STRICT_LATE', cast=lambda value: f'value={value}', strict=True
    )
    assert get_value() == 'value=not-an-int'
    # Without strict, the callable still returns its default on failure.
    assert biodome.environ.get_callable('STRICT_LATE', 10)() == 10
