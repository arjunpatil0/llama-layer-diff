"""Run from the repo root: python -I -m unittest discover -s tests"""
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def compare(a, b):
    r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "compare.py"), a, b], capture_output=True, text=True, cwd=ROOT)
    return r.returncode, r.stdout.strip().splitlines()[-1]


def demo(name):
    return os.path.join(ROOT, "demo", name + ".log")


class Compare(unittest.TestCase):
    def test_real_bug_names_first_tensor_in_run_order(self):
        code, line = compare(demo("real_bug_buggy"), demo("real_bug_fixed"))
        self.assertEqual(code, 1)
        self.assertIn("kqv_out-12", line)  # not attn_norm-17, which an alphabetical sort would give

    def test_same_logs(self):
        self.assertEqual(compare(demo("demo_same_a"), demo("demo_same_b")), (0, "SAME"))

    def test_different_ubatch_sizes_still_line_up(self):
        code, line = compare(demo("demo_diff_a"), demo("demo_diff_b"))
        self.assertEqual(code, 1)
        self.assertIn("position 8, l_out-0", line)

    def test_order_follows_log_not_name(self):
        # "zeta-0" runs before "alpha-0" and both differ: the first difference must be zeta-0.
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a.log"), os.path.join(d, "b.log")
            for path, h in ((a, "1111111111111111"), (b, "2222222222222222")):
                with open(path, "w") as f:
                    f.write(f"1 l_out-0 1 0 aaaaaaaaaaaaaaaa\n1 zeta-0 1 0 {h}\n1 alpha-0 1 0 {h}\n")
            self.assertIn("zeta-0", compare(a, b)[1])


if __name__ == "__main__":
    unittest.main()
