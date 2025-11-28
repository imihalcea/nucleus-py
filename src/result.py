from typing import List, Any


class Result:
    def __init__(self):
        pass

    def get_value(self):
        raise NotImplementedError()

    def get_error(self):
        raise NotImplementedError()

    def match(self, when_err, when_ok):
        if type(self) is Ok:
            return when_ok(self.get_value())
        elif type(self) is Err:
            return when_err(self.get_error())
        else:
            raise NotImplementedError()

    def map(self, fn):
        return self.match(lambda _: self, lambda value: Ok(fn(value)))

    def tap(self, action):
        if self.is_ok():
            action(self.get_value())
        return self

    def bind(self, fn):
        return self.match(lambda _: self, lambda value: fn(value))

    def is_ok(self):
        return type(self) is Ok

    def is_err(self):
        return type(self) is Err

    @staticmethod
    def collect(results):
        oks = []
        errs = []
        for r in results:
            if r.is_ok():
                oks.append(r.value)
            else:
                errs.append(r.error)
        return oks, errs

    @staticmethod
    def cascade_collect(results):
        collected_oks = []
        collected_errs = []
        for r in filter(lambda it: it is not None, results):
            oks, errs = r.match(
                lambda errors: ([], [errors]),
                lambda metrics: Result.collect(metrics)
            )
            collected_oks.append(oks)
            collected_errs.append(errs)
        return sum(collected_oks, []), sum(collected_errs,[])


class Ok(Result):
    def __init__(self, value):
        self.value = value

    def get_value(self):
        return self.value

    def get_error(self):
        raise Exception("this is not an error")

    def __eq__(self, other):
        if isinstance(other, Ok):
            return self.value == other.value
        return False

    def __str__(self):
        return f"OK [{self.value}]"


class Err(Result):
    def __init__(self, error: Any):
        self.error = error

    def __eq__(self, other):
        if isinstance(other, Err):
            return self.error == other.error
        return False

    def get_value(self):
        raise Exception("it's not a ok result")

    def get_error(self):
        return self.error

    def __str__(self):
        return f"Error [{self.error}]"

