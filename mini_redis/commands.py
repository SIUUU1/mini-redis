"""명령어를 실행하고 결과를 Redis 스타일 문자열로 만든다."""

from .parser import NotAnIntegerError, UnbalancedQuotesError, parse_int, tokenize
from .pubsub import PubSub, Subscriber
from .store import OutOfMemoryError, Store
from .structures.hash_map import HashMap

ERR_NOT_INTEGER = "(error) ERR value is not an integer or out of range"
ERR_OOM = "(error) OOM command not allowed when used_memory > 'maxmemory'"
ERR_QUOTES = "(error) ERR Protocol error: unbalanced quotes in request"
ERR_PATTERN = "(error) ERR pattern matching is not supported, use KEYS or KEYS *"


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
    """명령어 하나의 처리 함수와 허용하는 인자 개수 범위.

    max_args를 생략하면 인자 개수가 min_args로 고정된다.
    """

    __slots__ = ("handler", "min_args", "max_args")

    def __init__(self, handler, min_args, max_args=None):
        self.handler = handler
        self.min_args = min_args
        self.max_args = min_args if max_args is None else max_args


class CommandExecutor:
    """입력 한 줄을 받아 실행 결과 문자열을 돌려준다.

    명령어 이름 -> 처리 함수 표에도 직접 만든 HashMap을 사용한다.
    """

    def __init__(self, store=None):
        self._store = Store() if store is None else store
        self._pubsub = PubSub()
        self._subscriber = Subscriber()  # 이 CLI 세션

        self._commands = HashMap()
        self._commands.put("SET", Command(self._set, 2))
        self._commands.put("GET", Command(self._get, 1))
        self._commands.put("DEL", Command(self._del, 1))
        self._commands.put("EXISTS", Command(self._exists, 1))
        self._commands.put("DBSIZE", Command(self._dbsize, 0))
        self._commands.put("KEYS", Command(self._keys, 0, 1))  # KEYS 또는 KEYS *
        self._commands.put("CONFIG", Command(self._config, 3))
        self._commands.put("INFO", Command(self._info, 1))
        self._commands.put("EXPIRE", Command(self._expire, 2))
        self._commands.put("TTL", Command(self._ttl, 1))
        self._commands.put("SUBSCRIBE", Command(self._subscribe, 1))
        self._commands.put("PUBLISH", Command(self._publish, 2))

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
        if not command.min_args <= len(tokens) <= command.max_args:
            return err_wrong_args(name)
        try:
            return command.handler(*tokens)
        except NotAnIntegerError:
            return ERR_NOT_INTEGER
        except OutOfMemoryError:
            return ERR_OOM

    def next_message(self):
        """이 세션이 받은 Pub/Sub 메시지를 하나 꺼내 출력 형식으로 반환한다."""
        received = self._subscriber.next_message()
        if received is None:
            return None
        channel, message = received
        return "1. {}\n2. {}\n3. {}".format(
            format_string("message"), format_string(channel), format_string(message)
        )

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

    def _keys(self, pattern="*"):
        # 패턴 매칭은 과제 범위 밖이다. Redis에서 습관처럼 쓰는 KEYS *만 받는다.
        if pattern != "*":
            return ERR_PATTERN
        keys = self._store.keys()
        if len(keys) == 0:
            return "(empty array)"
        return "\n".join(
            "{}. {}".format(number, format_string(key))
            for number, key in enumerate(keys, start=1)
        )

    def _config(self, action, option, value):
        if action.upper() != "SET" or option.lower() != "maxmemory":
            return err_unknown_command("CONFIG {} {}".format(action, option))
        limit = parse_int(value)
        if limit < 0:
            return ERR_NOT_INTEGER
        self._store.set_maxmemory(limit)
        return "OK"

    def _info(self, section):
        if section.lower() != "memory":
            return err_unknown_command("INFO {}".format(section))
        return "used_memory:{}\nmaxmemory:{}\nevicted_keys:{}".format(
            *self._store.memory_info()
        )

    def _expire(self, key, seconds):
        return format_integer(1 if self._store.expire(key, parse_int(seconds)) else 0)

    def _ttl(self, key):
        return format_integer(self._store.ttl(key))

    def _subscribe(self, channel):
        count = self._pubsub.subscribe(self._subscriber, channel)
        return "1. {}\n2. {}\n3. {}".format(
            format_string("subscribe"), format_string(channel), format_integer(count)
        )

    def _publish(self, channel, message):
        return format_integer(self._pubsub.publish(channel, message))
