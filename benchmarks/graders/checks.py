"""Strict scoring helpers for public, fictional tasks."""

from tokenmaxx.match import digest


def exact(actual, expected):
    return digest(actual) == digest(expected)


def supported_format(source, draft):
    if type(draft) is not dict or set(draft) != {"answer", "support"}:
        return False
    answer, quote = draft["answer"], draft["support"]
    return (
        type(answer) is str
        and type(quote) is str
        and 1 <= len(answer.split()) <= 60
        and 8 <= len(quote.strip()) <= 100
        and " ".join(quote.split()) in " ".join(source.split())
    )


def score(expected, replies, check=exact):
    if type(replies) is not list or len(replies) != len(expected):
        raise ValueError("Supply one ordered response per task")
    return sum(check(reply, key) for reply, key in zip(replies, expected, strict=True))
