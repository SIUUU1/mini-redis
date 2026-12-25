"""명령어 동작 테스트. 과제 문서의 규칙을 항목별로 확인한다."""

import unittest

from mini_redis.commands import ERR_NOT_INTEGER, ERR_OOM, ERR_QUOTES, CommandExecutor


class CommandTestCase(unittest.TestCase):
    def setUp(self):
        self.executor = CommandExecutor()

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
        self.check("SET user:2 Bob", "OK")
        self.check("KEYS", '1. "user:2"')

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
        self.check("SET a 12345", ERR_OOM)
        self.check("GET a", '"1"')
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


class ErrorTest(CommandTestCase):
    def test_unknown_command(self):
        self.check("HELLO", "(error) ERR unknown command 'HELLO'")

    def test_wrong_number_of_arguments(self):
        for line in ("GET", "SET a", "SET a b c", "DEL", "EXISTS", "DBSIZE x", "KEYS *",
                     "CONFIG SET maxmemory", "INFO"):
            name = line.split()[0]
            self.check(line, "(error) ERR wrong number of arguments for '{}' command".format(name))

    def test_invalid_integers(self):
        for value in ("abc", "-1", "1.5", "1_000", '""', "9223372036854775808"):
            self.check("CONFIG SET maxmemory " + value, ERR_NOT_INTEGER)

    def test_unbalanced_quotes(self):
        self.check('SET a "x', ERR_QUOTES)
        self.check('SET a "x"y', ERR_QUOTES)
        self.check("EXISTS a", "(integer) 0")


if __name__ == "__main__":
    unittest.main()
