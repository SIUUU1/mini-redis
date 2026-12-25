"""명령어를 실행하고 결과를 Redis 스타일 문자열로 만든다."""

from .parser import UnbalancedQuotesError, tokenize
from .store import Store
from .structures.hash_map import HashMap

ERR_QUOTES = "(error) ERR Protocol error: unbalanced quotes in request"


def err_unknown_command(name):
    return "(error) ERR unknown command '{}'".format(name)


def err_wrong_args(name):
    return "(error) ERR wrong number of arguments for '{}' command".format(name)


def format_integer(number):
    return "(integer) {}".format(number)


def format_string(text):
    """문자열을 큰따옴표로 감싼다. 안에 있는 따옴표와 역슬래시는 이스케이프한다."""
    return '"{}"'.format(text.replace("\\", "\\\\").replace('"', '\\"'))


class Command:
    """명령어 하나의 처리 함수와 필요한 인자 개수."""

    __slots__ = ("handler", "arg_count")

    def __init__(self, handler, arg_count):
        self.handler = handler
        self.arg_count = arg_count


class CommandExecutor:
    """입력 한 줄을 받아 실행 결과 문자열을 돌려준다.

    명령어 이름 -> 처리 함수 표에도 직접 만든 HashMap을 사용한다.
    """

    def __init__(self, store=None):
        self._store = Store() if store is None else store

        self._commands = HashMap()
        self._commands.put("SET", Command(self._set, 2))
        self._commands.put("GET", Command(self._get, 1))
        self._commands.put("DEL", Command(self._del, 1))
        self._commands.put("EXISTS", Command(self._exists, 1))
        self._commands.put("DBSIZE", Command(self._dbsize, 0))
        self._commands.put("KEYS", Command(self._keys, 0))

    def execute(self, line):
        """한 줄을 실행한다. 빈 줄이면 빈 문자열을 반환한다."""
        try:
            tokens = tokenize(line)
        except UnbalancedQuotesError:
            return ERR_QUOTES
        if len(tokens) == 0:
            return ""

        name = tokens.remove(0)  # 남은 tokens는 인자들
        command = self._commands.get(name.upper())
        if command is None:
            return err_unknown_command(name)
        if len(tokens) != command.arg_count:
            return err_wrong_args(name)
        return command.handler(*tokens)

    # ---- 명령어 처리 함수 ----

    def _set(self, key, value):
        self._store.set(key, value)
        return "OK"

    def _get(self, key):
        value = self._store.get(key)
        return "(nil)" if value is None else format_string(value)

    def _del(self, key):
        return format_integer(1 if self._store.delete(key) else 0)

    def _exists(self, key):
        return format_integer(1 if self._store.exists(key) else 0)

    def _dbsize(self):
        return format_integer(self._store.dbsize())

    def _keys(self):
        keys = self._store.keys()
        if len(keys) == 0:
            return "(empty array)"
        return "\n".join(
            "{}. {}".format(number, format_string(key))
            for number, key in enumerate(keys, start=1)
        )
