import unittest

import nav2_playground_viz


class ImportTest(unittest.TestCase):
    def test_package_imports(self):
        self.assertIsNotNone(nav2_playground_viz)


if __name__ == "__main__":
    unittest.main()

