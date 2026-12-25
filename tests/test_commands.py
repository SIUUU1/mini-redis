"""명령어 동작 테스트. 과제 문서의 규칙을 항목별로 확인한다."""

import unittest

from mini_redis.commands import ERR_QUOTES, CommandExecutor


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


class ErrorTest(CommandTestCase):
    def test_unknown_command(self):
        self.check("HELLO", "(error) ERR unknown command 'HELLO'")

    def test_wrong_number_of_arguments(self):
        for line in ("GET", "SET a", "SET a b c", "DEL", "EXISTS", "DBSIZE x", "KEYS *"):
            name = line.split()[0]
            self.check(line, "(error) ERR wrong number of arguments for '{}' command".format(name))

    def test_unbalanced_quotes(self):
        self.check('SET a "x', ERR_QUOTES)
        self.check('SET a "x"y', ERR_QUOTES)
        self.check("EXISTS a", "(integer) 0")


if __name__ == "__main__":
    unittest.main()
