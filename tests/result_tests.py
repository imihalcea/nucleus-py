import unittest
from cortex.src.nucleus.result import Ok, Err, Result

class Dummy:
    def __init__(self):
        self.calls = 0
        pass

    def call(self):
        self.calls = self.calls + 1


class ResultTests(unittest.TestCase):
    def test_match_ok(self):
        ok = Ok(1)
        res = ok.match(lambda err: print(err), lambda x: x + 1)
        self.assertEqual(2, res)

    def test_match_err(self):
        err = Err("boom")
        res = err.match(lambda msg: f"error was {msg}", lambda x: x + 1)
        self.assertEqual("error was boom", res)

    def test_map_ok(self):
        ok = Ok(1)
        res = ok.map(lambda _: "one")
        self.assertEqual("one", res.value)

    def test_map_err(self):
        err = Err("boom")
        res = err.map(lambda x: x + 1)
        self.assertEqual("boom", res.error)

    def test_bind_ok(self):
        def f(x):
            return Ok(x + 1)

        ok = Ok(2)
        res = ok.bind(f)
        self.assertEqual(3, res.value)

    def test_bind_err(self):
        def f(x):
            return Ok(x + 1)

        err = Err("boom")
        res = err.bind(f)
        self.assertEqual("boom", res.error)

    def test_tap_ok(self):
        dummy = Dummy()
        ok = Ok(2)
        res = ok.tap(lambda _: dummy.call())
        self.assertEqual(2, res.value)
        self.assertEqual(1, dummy.calls)

    def test_tap_err(self):
        dummy = Dummy()
        err = Err(2)
        res = err.tap(lambda _: dummy.call())
        self.assertEqual(0, dummy.calls)

    def test_collect(self):
        oks, errs = Result.collect([Ok(1), Ok(2), Err("boom"), Ok(4), Err("boom")])
        self.assertListEqual([1, 2, 4], oks)
        self.assertListEqual(["boom", "boom"], errs)

    def test_cascade_collect_nominal(self):
        results = [
            Ok([Ok(1), Ok(2)]),
            Err("boom")
        ]
        oks, errs = Result.cascade_collect(results)
        self.assertListEqual([1, 2], oks)
        self.assertListEqual(["boom"], errs)

    def test_cascade_collect_mix(self):
        results = [
            Ok([Ok(1), Ok(2), Err("aye")]),
            Err("boom")
        ]
        oks, errs = Result.cascade_collect(results)
        self.assertListEqual([1, 2], oks)
        self.assertListEqual(["aye", "boom"], errs)


if __name__ == '__main__':
    unittest.main()
