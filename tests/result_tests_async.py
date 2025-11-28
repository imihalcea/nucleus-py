import asyncio
import unittest
from time import time
from typing import Optional

from cortex.src.nucleus.result import Result, Ok
from cortex.src.nucleus.task import Task
from cortex.src.nucleus.task import Sequential, Parallel
from logging import getLogger


class Add(Task):


    def __init__(self, n: int):
        super().__init__()
        self.logger = getLogger(__name__)
        self.n = n

    def _run(self, data) -> Optional[Result]:
        pass

    async def _run_async(self, data) -> Optional[Result]:
        delay = 0.2
        await asyncio.sleep(delay)
        return self.ok(data + self.n)


class Sub(Task):
    def __init__(self, n: int):
        super().__init__()
        self.logger = getLogger(__name__)
        self.n = n

    def _run(self, data) -> Optional[Result]:
        return self.ok(data - self.n)

    async def _run_async(self, data) -> Optional[Result]:
        delay = 0.2
        await asyncio.sleep(delay)
        return self.ok(data - self.n)

class SequentialTasksCase(unittest.IsolatedAsyncioTestCase):
    async def test_simple_sequential_tasks(self):
        sut = Sequential([
            Add(2),
            Sub(1)
        ])
        # measure time
        start_time = time()
        result = await sut.run_async(2)
        end_time = time()
        self.assertEqual(result, Ok(3))
        self.assertAlmostEqual(end_time - start_time, 0.4, delta=0.01)

    async def test_simple_parallel_tasks(self):
        sut = Parallel([
            Add(2),
            Sub(1)
        ])
        # measure time
        start_time = time()
        result = await sut.run_async(2)
        end_time = time()
        self.assertEqual(result.get_value(), [Ok(4), Ok(1)])
        self.assertAlmostEqual(end_time - start_time, 0.2, delta=0.01)

    async def test_parallel_tasks_composed_of_sequential_tasks(self):
        sut = Parallel([
            Sequential([
                Add(2),
                Sub(1)
            ]),
            Sequential([
                Add(3),
                Sub(4)
            ])
        ])
        # measure time
        start_time = time()
        result = await sut.run_async(2)
        end_time = time()
        self.assertEqual(result.get_value(), [Ok(3), Ok(1)])
        self.assertAlmostEqual(end_time - start_time, 0.4, delta=0.01)