"""Unit tests for the Qinano Agent demo's task-check logic.

Run: python3 -m unittest test_qinano_demo -v
"""

import unittest

from qinano_demo import task_status


def tx(method):
    return (None, {"method": method})


class TaskStatusTest(unittest.TestCase):
    def test_no_transactions(self):
        self.assertEqual(task_status([]), (False, False))

    def test_swap_only(self):
        self.assertEqual(task_status([tx("swapExactETHForTokens")]), (True, False))

    def test_liquidity_only(self):
        self.assertEqual(task_status([tx("addLiquidityETH")]), (False, True))

    def test_both_done(self):
        todays = [tx("swapExactTokensForETH"), tx("addLiquidity")]
        self.assertEqual(task_status(todays), (True, True))

    def test_unrelated_methods_ignored(self):
        todays = [tx("transfer"), tx("approve"), tx(None)]
        self.assertEqual(task_status(todays), (False, False))


if __name__ == "__main__":
    unittest.main()
