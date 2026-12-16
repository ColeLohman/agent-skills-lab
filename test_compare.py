import unittest

import compare


class Comparison(unittest.TestCase):
    def test_scores_and_regressions(self):
        for size, expected in [(8, [(17,19,4,2),(6,10,4,0)]), (4, [(11,17,6,0),(8,10,3,1)])]:
            data = compare.read(f"paired-{size}b.json")
            self.assertEqual(data["model"], f"qwen3:{size}b")
            rows = compare.score(data)
            self.assertEqual(len({r[1] for r in rows}),36)
            for group, totals in zip(("original","new"),expected):
                pairs = [(a,b) for split,_,a,b in rows if split == group]
                self.assertEqual((sum(a for a,b in pairs), sum(b for a,b in pairs),
                                  sum(not a and b for a,b in pairs),
                                  sum(a and not b for a,b in pairs)), totals)
            self.assertEqual({k for s,k,a,b in rows if s=="new" and not b},
                             {"coordinator-new-2","brief-new-1"})

    def test_snapshot_integrity(self):
        data = compare.read("paired-8b.json")
        data["answers"]["brief-new-1"][1][1] = True
        with self.assertRaises(ValueError):
            compare.score(data)
        data["design"] = "other"
        with self.assertRaises(ValueError):
            compare.score(data)
