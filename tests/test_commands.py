"""명령어 동작 테스트. 과제 문서의 규칙을 항목별로 확인한다."""

import unittest

from mini_redis.commands import (
    ERR_NOT_INTEGER,
    ERR_OOM,
    ERR_PATTERN,
    ERR_QUOTES,
    CommandExecutor,
)
from mini_redis.store import Store


class FakeClock:
    """실제로 기다리지 않고 시간을 앞으로 돌리는 테스트용 시계."""

    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class CommandTestCase(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.executor = CommandExecutor(Store(self.clock))

    def check(self, line, expected):
        self.assertEqual(self.executor.execute(line), expected, line)


class StringCommandTest(CommandTestCase):
    def test_set_get_del_exists_dbsize(self):
        self.check("GET name", "(nil)")
        self.check('SET name "Alice"', "OK")
        self.check("GET name", '"Alice"')
        self.check("EXISTS name", "(integer) 1")
        self.check("DBSIZE", "(integer) 1")
        self.check("DEL name", "(integer) 1")
        self.check("DEL name", "(integer) 0")
        self.check("EXISTS name", "(integer) 0")
        self.check("DBSIZE", "(integer) 0")

    def test_keys(self):
        self.check("KEYS", "(empty array)")
        self.check("KEYS *", "(empty array)")
        self.check("SET user:2 Bob", "OK")
        self.check("KEYS", '1. "user:2"')
        self.check("KEYS *", '1. "user:2"')
        self.check('KEYS "*"', '1. "user:2"')

    def test_keys_rejects_other_patterns(self):
        self.check("SET user:2 Bob", "OK")
        for pattern in ("user:*", "*2", "?", "user:2"):
            self.check("KEYS " + pattern, ERR_PATTERN)

    def test_values(self):
        self.check('SET msg "hello world"', "OK")
        self.check("GET msg", '"hello world"')
        self.check('SET msg ""', "OK")
        self.check("GET msg", '""')
        self.check(r'SET msg "say \"hi\""', "OK")
        self.check("GET msg", r'"say \"hi\""')

    def test_command_name_is_case_insensitive(self):
        self.check("set a 1", "OK")
        self.check("Get a", '"1"')


class MemoryTest(CommandTestCase):
    def info(self):
        return self.executor.execute("INFO memory")

    def test_example_from_assignment(self):
        self.check("CONFIG SET maxmemory 30", "OK")
        self.check('SET user:1 "Alice"', "OK")
        self.check('SET user:2 "Bob"', "OK")
        self.check('SET user:3 "Charlie"', "OK")
        self.check("GET user:1", "(nil)")
        self.assertEqual(self.info(), "used_memory:22\nmaxmemory:30\nevicted_keys:1")

    def test_used_memory_counts_utf8_bytes(self):
        self.check("SET 이름 시우", "OK")  # 한글은 글자당 3바이트
        self.assertEqual(self.info(), "used_memory:12\nmaxmemory:0\nevicted_keys:0")
        self.check("SET 이름 a", "OK")  # 덮어쓰면 차이만큼만 바뀐다
        self.assertEqual(self.info(), "used_memory:7\nmaxmemory:0\nevicted_keys:0")
        self.check("DEL 이름", "(integer) 1")
        self.assertEqual(self.info(), "used_memory:0\nmaxmemory:0\nevicted_keys:0")

    def test_get_and_overwrite_refresh_lru_but_exists_does_not(self):
        self.check("CONFIG SET maxmemory 6", "OK")  # 2바이트짜리 3개까지
        for key in ("a", "b", "c"):
            self.check("SET {} 1".format(key), "OK")
        self.check("GET a", '"1"')
        self.check("EXISTS b", "(integer) 1")
        self.check("SET d 1", "OK")  # 순서 b < c < a 이므로 b 제거
        self.check("EXISTS b", "(integer) 0")
        self.check("SET c 2", "OK")
        self.check("SET e 1", "OK")  # 순서 a < d < c 이므로 a 제거
        self.check("EXISTS a", "(integer) 0")
        self.check("EXISTS c", "(integer) 1")

    def test_exact_limit_is_allowed_and_many_keys_can_be_evicted(self):
        self.check("CONFIG SET maxmemory 6", "OK")
        for key in ("a", "b", "c"):
            self.check("SET {} 1".format(key), "OK")
        self.assertEqual(self.info(), "used_memory:6\nmaxmemory:6\nevicted_keys:0")
        self.check("SET d 12345", "OK")
        self.check("KEYS", '1. "d"')
        self.assertEqual(self.info(), "used_memory:6\nmaxmemory:6\nevicted_keys:3")

    def test_oom_leaves_existing_data_untouched(self):
        self.check("CONFIG SET maxmemory 5", "OK")
        self.check("SET a 1", "OK")
        self.check("EXPIRE a 10", "(integer) 1")
        self.check("SET a 12345", ERR_OOM)
        self.check("GET a", '"1"')
        self.check("TTL a", "(integer) 10")
        self.assertEqual(self.info(), "used_memory:2\nmaxmemory:5\nevicted_keys:0")

    def test_lowered_limit_applies_on_next_set(self):
        for key in ("a", "b", "c"):
            self.check("SET {} 1".format(key), "OK")
        self.check("CONFIG SET maxmemory 4", "OK")
        self.check("DBSIZE", "(integer) 3")
        self.check("SET d 1", "OK")
        self.check("DBSIZE", "(integer) 2")

    def test_zero_means_unlimited(self):
        self.check("CONFIG SET maxmemory 2", "OK")
        self.check("CONFIG SET maxmemory 0", "OK")
        self.check("SET key long-value", "OK")

    def test_evicted_key_loses_its_ttl(self):
        self.check("CONFIG SET maxmemory 2", "OK")
        self.check("SET a 1", "OK")
        self.check("EXPIRE a 10", "(integer) 1")
        self.check("SET b 1", "OK")  # a 제거
        self.check("SET a 2", "OK")  # b 제거, a 재생성
        self.check("TTL a", "(integer) -1")
        self.clock.now += 11
        self.check("GET a", '"2"')


class TtlTest(CommandTestCase):
    def test_expire_and_ttl(self):
        self.check("EXPIRE a 3", "(integer) 0")
        self.check("TTL a", "(integer) -2")
        self.check("SET a 1", "OK")
        self.check("TTL a", "(integer) -1")
        self.check("EXPIRE a 3", "(integer) 1")
        self.clock.now += 0.5
        self.check("TTL a", "(integer) 2")
        self.clock.now += 2.5  # 정확히 3초가 되는 순간 만료
        self.check("GET a", "(nil)")
        self.check("TTL a", "(integer) -2")

    def test_set_clears_ttl(self):
        self.check("SET a 1", "OK")
        self.check("EXPIRE a 3", "(integer) 1")
        self.check("SET a 2", "OK")
        self.check("TTL a", "(integer) -1")
        self.clock.now += 5
        self.check("GET a", '"2"')

    def test_expire_again_replaces_previous_ttl(self):
        self.check("SET a 1", "OK")
        self.check("EXPIRE a 3", "(integer) 1")
        self.check("EXPIRE a 100", "(integer) 1")
        self.clock.now += 5
        self.check("TTL a", "(integer) 95")

    def test_non_positive_seconds_delete_immediately(self):
        for seconds in ("0", "-1"):
            self.check("SET a 1", "OK")
            self.check("EXPIRE a " + seconds, "(integer) 1")
            self.check("EXISTS a", "(integer) 0")

    def test_deleted_key_does_not_inherit_ttl(self):
        self.check("SET a 1", "OK")
        self.check("EXPIRE a 3", "(integer) 1")
        self.check("DEL a", "(integer) 1")
        self.check("SET a 2", "OK")
        self.clock.now += 5
        self.check("GET a", '"2"')

    def test_expired_keys_disappear_from_every_command(self):
        for key in ("a", "b", "c"):
            self.check("SET {} 1".format(key), "OK")
        self.check("EXPIRE a 1", "(integer) 1")
        self.check("EXPIRE b 2", "(integer) 1")
        self.clock.now += 3
        self.check("DBSIZE", "(integer) 1")
        self.check("KEYS", '1. "c"')
        self.check("DEL a", "(integer) 0")
        self.check("EXPIRE b 10", "(integer) 0")
        # 만료는 LRU 제거가 아니므로 evicted_keys에 세지 않는다.
        self.check("INFO memory", "used_memory:2\nmaxmemory:0\nevicted_keys:0")


class ErrorTest(CommandTestCase):
    def test_unknown_command(self):
        self.check("HELLO", "(error) ERR unknown command 'HELLO'")

    def test_wrong_number_of_arguments(self):
        for line in ("GET", "SET a", "SET a b c", "DEL", "EXISTS", "DBSIZE x", "KEYS * x",
                     "CONFIG SET maxmemory", "INFO", "EXPIRE a", "TTL"):
            name = line.split()[0]
            self.check(line, "(error) ERR wrong number of arguments for '{}' command".format(name))

    def test_invalid_integers(self):
        for value in ("abc", "-1", "1.5", "1_000", '""', "9223372036854775808"):
            self.check("CONFIG SET maxmemory " + value, ERR_NOT_INTEGER)
        self.check("SET a 1", "OK")
        self.check("EXPIRE a soon", ERR_NOT_INTEGER)
        self.check("TTL a", "(integer) -1")

    def test_unbalanced_quotes(self):
        self.check('SET a "x', ERR_QUOTES)
        self.check('SET a "x"y', ERR_QUOTES)
        self.check("EXISTS a", "(integer) 0")


class PubSubTest(CommandTestCase):
    def test_publish_without_subscriber(self):
        self.check("PUBLISH news hi", "(integer) 0")
        self.assertIsNone(self.executor.next_message())

    def test_messages_arrive_in_order_and_once(self):
        self.check("SUBSCRIBE news", '1. "subscribe"\n2. "news"\n3. (integer) 1')
        self.check("SUBSCRIBE news", '1. "subscribe"\n2. "news"\n3. (integer) 1')
        self.check("PUBLISH news first", "(integer) 1")
        self.check("PUBLISH news second", "(integer) 1")
        self.assertEqual(self.executor.next_message(), '1. "message"\n2. "news"\n3. "first"')
        self.assertEqual(self.executor.next_message(), '1. "message"\n2. "news"\n3. "second"')
        self.assertIsNone(self.executor.next_message())


if __name__ == "__main__":
    unittest.main()
