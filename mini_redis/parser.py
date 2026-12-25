"""입력 한 줄을 토큰으로 나누고 정수를 해석한다."""

from .structures.dynamic_array import DynamicArray

INT64_MAX = 2 ** 63 - 1


class NotAnIntegerError(Exception):
    """정수로 해석할 수 없거나 64비트 범위를 벗어날 때 발생한다."""


class UnbalancedQuotesError(Exception):
    """큰따옴표가 닫히지 않았거나, 닫힌 뒤 공백 없이 글자가 이어질 때 발생한다."""


def tokenize(line):
    """공백으로 토큰을 나눈다. 큰따옴표로 감싼 부분은 공백을 포함할 수 있다.

    따옴표 안에서는 \\" 와 \\\\ 를 각각 " 와 \\ 로 해석한다.
    예) SET msg "hello world"  ->  SET / msg / hello world
    """
    tokens = DynamicArray()
    i = 0
    while i < len(line):
        if line[i].isspace():
            i += 1
        elif line[i] == '"':
            token, i = _read_quoted(line, i + 1)
            tokens.append(token)
        else:
            start = i
            while i < len(line) and not line[i].isspace():
                i += 1
            tokens.append(line[start:i])
    return tokens


def _read_quoted(line, i):
    """여는 따옴표 다음 위치부터 읽어 (토큰, 다음 위치)를 반환한다."""
    token = ""
    while i < len(line):
        char = line[i]
        if char == '"':
            i += 1
            if i < len(line) and not line[i].isspace():
                raise UnbalancedQuotesError()
            return token, i
        if char == "\\" and line[i + 1:i + 2] in ('"', "\\"):
            i += 1
            char = line[i]
        token += char
        i += 1
    raise UnbalancedQuotesError()


def parse_int(text):
    """64비트 범위의 10진 정수를 해석한다. 아니면 NotAnIntegerError.

    int()만 쓰면 "1_000"이나 " 5"도 통과하므로 숫자 여부를 먼저 검사한다.
    """
    digits = text[1:] if text.startswith("-") else text
    if not (digits.isascii() and digits.isdigit()) or len(digits) > 19:
        raise NotAnIntegerError(text)
    number = int(text)
    if not -INT64_MAX - 1 <= number <= INT64_MAX:
        raise NotAnIntegerError(text)
    return number
