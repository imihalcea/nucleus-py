import logging
import asyncio
import traceback
from cortex.src.nucleus.result import Result, Ok, Err
from typing import Optional, List
from abc import ABC, abstractmethod
from opentelemetry import trace


def try_run(task:"Task", x):
    try:
        return task.run(x)
    except Exception as ex:
        logging.error(f"An exception of type {type(ex).__name__} occurred. Arguments:\n{ex.args}")
        logging.error(traceback.format_exc())
        return task.err("Unexpected error occurred.")

async def try_run_async(task: "Task", data) -> Result:
    try:
        return await task.run_async(data)
    except Exception as e:
        return Err(f"Task[{task.name}]: {str(e)}")

class Task(ABC):
    def __init__(self, tasks: List["Task"] = None, guard=None, tracer_name:str=None, retries:int = 1):
        self.tasks = tasks if tasks is not None else []
        self.guard = guard if guard is not None else lambda _: True
        self.name = self.__class__.__name__
        self.retries = retries
        self.tracer_name = tracer_name if tracer_name is not None else self.name

    def run(self, data) -> Optional[Result]:
        with trace.get_tracer(self.tracer_name).start_as_current_span(self.name):
            return self._run(data)

    @abstractmethod
    def _run(self, data) -> Optional[Result]:
        raise NotImplementedError

    async def run_async(self, data) -> Optional[Result]:
        retries = self.retries
        tracer = trace.get_tracer(self.tracer_name)
        with tracer.start_as_current_span(self.name):
            result = await self._run_async(data)
            while retries > 0 and result.is_err():
                logging.info(f"Retrying task {self.name}...")
                retries -= 1
                with tracer.start_as_current_span(self.name):
                    result = await self._run_async(data)
        return result

    @abstractmethod
    async def _run_async(self, data) -> Optional[Result]:
        raise NotImplementedError

    def ok(self, data):
        return Ok(data)

    def err(self, error):
        return Err(f"Task[{self.name}]: {error}")


class Sequential(Task):
    def __init__(self, tasks: List[Task], guard=None):
        super().__init__(tasks, guard)
        self.tasks = tasks

    def _run(self, data) -> Optional[Result]:
        if data is None:
            return None

        if not self.guard(data):
            return None

        x = self.ok(data)
        for task in self.tasks:
            x = x.bind(lambda r: try_run(task, r))
        return x

    async def _run_async(self, data) -> Optional[Result]:
        if data is None:
            return None

        if not self.guard(data):
            return None

        x = self.ok(data)

        for task in self.tasks:
            if x.is_err():
                return x

            r = await try_run_async(task, x.get_value())
            x = r  # x becomes the result of the subtask

            if x.is_err():
                # Stop if we get an error
                return x

        return x

class Parallel(Task):
    def _run(self, data) -> Optional[Result]:
        results = []

        if data is None:
            return None

        if not self.guard(data):
            return self.ok(results)

        for task in self.tasks:
            results.append(try_run(task, data))

        if self.transform is None:
            return self.ok(results)
        else:
            return self.ok(self.transform(results))

    async def _run_async(self, data) -> Optional[Result]:
        if data is None:
            return None
        if not self.guard(data):
            return self.ok([])

        coros = [task.run_async(data) for task in self.tasks]

        results = await asyncio.gather(*coros, return_exceptions=True)

        cleaned_results = []
        for res in results:
            if isinstance(res, Exception):
                cleaned_results.append(Err(f"Parallel task error: {str(res)}"))
            else:
                cleaned_results.append(res)

        if self.transform is None:
            return self.ok(cleaned_results)
        else:
            return self.ok(self.transform(cleaned_results))

    def __init__(self, tasks: List[Task], transform=None, guard=None):
        super().__init__(tasks, guard)
        self.transform = transform
