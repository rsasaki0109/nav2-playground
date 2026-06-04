import unittest

from nav2_playground_eval.metrics.path_length import path_length
from nav2_playground_eval.metrics.success import navigation_success
from nav2_playground_eval.metrics.time_to_goal import estimate_time_to_goal


class MetricTest(unittest.TestCase):
    def test_path_length_uses_goal_segments(self):
        points = [{"x": 0, "y": 0}, {"x": 3, "y": 4}, {"x": 6, "y": 8}]
        self.assertEqual(path_length(points), 10.0)

    def test_time_to_goal_estimate(self):
        self.assertEqual(estimate_time_to_goal(3.0, 0.5), 6.0)

    def test_navigation_success_requires_no_timeout_or_error(self):
        self.assertTrue(navigation_success(False, None))
        self.assertFalse(navigation_success(True, None))
        self.assertFalse(navigation_success(False, "failed"))


if __name__ == "__main__":
    unittest.main()

