import unittest
from typing import Optional, List

from cortex.src.nucleus.result import Result, Ok, Err
from cortex.src.nucleus.task import Task, Sequential, Parallel


class V:
    def __init__(self, value):
        self.value = value

    def __eq__(self, other):
        if isinstance(other, V):
            return self.value == other.value
        return False


class E:
    def __init__(self, value):
        self.value = value

    def __eq__(self, other):
        if isinstance(other, E):
            return self.value == other.value
        return False


class Add(Task):
    def __init__(self, n: int):
        super().__init__()
        self.n = n

    def _run(self, data) -> Optional[Result]:
        return self.ok(data + self.n)


class Div(Task):
    def __init__(self, n: int):
        super().__init__()
        self.n = n

    def _run(self, data) -> Optional[Result]:
        if self.n == 0:
            return self.err("Can't divide by zero")
        return self.ok(data / self.n)


class Times(Task):
    def __init__(self, n: int):
        super().__init__()
        self.n = n

    def _run(self, data) -> Optional[Result]:
        return self.ok(data * self.n)


class Boom(Task):
    def __init__(self):
        super().__init__()

    def _run(self, data) -> Optional[Result]:
        raise SystemError()


class SequentialTasksCase(unittest.TestCase):
    def test_when_all_tasks_are_succeeding(self):
        sut = Sequential([
            Add(1),
            Times(2),
            Div(3)
        ])
        self.assertEqual(sut.run(5), Ok(4.0))

    def test_when_one_task_if_failing(self):
        sut = Sequential([
            Add(1),
            Div(0),
            Times(2)
        ])
        self.assertEqual(sut.run(4), Err("Task[Div]: Can't divide by zero"))

    def test_when_one_task_throws_unexpected_error(self):
        sut = Sequential([
            Add(1),
            Boom(),
            Times(2)
        ])
        self.assertEqual(sut.run(4), Err("Task[Boom]: Unexpected error occurred."))

    def test_when_input_is_none(self):
        sut = Sequential([
            Add(1),
            Times(2),
            Div(3)
        ])
        self.assertEqual(sut.run(None), None)

    def test_guard_not_satisfied(self):
        sut = Sequential([
            Add(1),
            Times(2),
            Div(3)
        ], guard=lambda x: x > 0)
        self.assertEqual(sut.run(0), None)

    def test_guard_is_satisfied(self):
        sut = Sequential([
            Add(1),
            Times(2)
        ], guard=lambda x: x > 0)
        self.assertEqual(sut.run(1), Ok(4))


class ParallelTasksCase(unittest.TestCase):
    def test_when_all_tasks_are_succeeding(self):
        sut = Parallel([
            Add(1),
            Times(2),
            Div(2)
        ])
        self.assertListEqual(sut.run(5).value, [Ok(6), Ok(10), Ok(2.5)])

    def test_when_guard_is_not_satisfied(self):
        sut = Parallel([
            Add(1),
            Times(2)
        ], guard=lambda x: x > 0)
        self.assertListEqual(sut.run(0).get_value(), [])

    def test_when_guard_is_satisfied(self):
        sut = Parallel([
            Add(1),
            Times(2)
        ], guard=lambda x: x > 0)
        self.assertListEqual(sut.run(1).get_value(), [Ok(2), Ok(2)])

    def test_when_one_tasks_is_failing(self):
        sut = Parallel([
            Add(1),
            Div(0),
            Times(2)
        ])
        self.assertListEqual(sut.run(5).value, [Ok(6), Err("Task[Div]: Can't divide by zero"), Ok(10)])

    def test_when_one_task_throws_unexpected_error(self):
        sut = Parallel([
            Add(1),
            Boom(),
            Times(2)
        ])
        self.assertEqual(sut.run(5).get_value(), [Ok(6), Err("Task[Boom]: Unexpected error occurred."), Ok(10)])

    def test_output_transform(self):
        def transform(results: List[Result]):
            oks, errs = Result.collect(results)
            return list(map(lambda v: V(v), oks)), list(map(lambda e: E(e), errs))

        sut = Parallel([
            Add(1),
            Div(0),
            Times(2)
        ], transform)

        values, errors = sut.run(5).get_value()
        self.assertListEqual(values, [V(6), V(10)])
        self.assertListEqual(errors, [E("Task[Div]: Can't divide by zero")])

    def test_nested_sequential_and_simple_task(self):
        sut = Sequential([
            Sequential([
                Add(1),
                Add(2)
            ]),
            Times(2)
        ])
        self.assertEqual(sut.run(5), Ok(16))

    def test_create_ok(self):
        sut = Add(1)
        self.assertEqual(sut.ok(5), Ok(5))

    def test_create_err(self):
        sut = Add(1)
        self.assertEqual(sut.err("error message"), Err("Task[Add]: error message"))

    def test_toto(self):
        import os
        x = os.path.abspath(__file__)
        parent_dir = os.path.dirname(os.path.dirname(x))
        print(x)
