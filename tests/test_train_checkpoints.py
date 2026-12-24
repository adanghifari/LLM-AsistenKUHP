"""Early stopping and checkpoint choice in scripts/train.py, without loading a model."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from train import best_steps, evaluation_losses, evaluations_since_best


class CheckpointChoiceTests(unittest.TestCase):
    def test_losses_are_read_from_the_checkpointed_history(self):
        history = [{"step": 1, "loss": 2.0}, {"step": 100, "eval_loss": 0.5}, {"step": 100, "loss": 0.6}]
        self.assertEqual(evaluation_losses(history), {100: 0.5})

    def test_evaluations_since_the_best_loss(self):
        self.assertEqual(evaluations_since_best({}), 0)
        self.assertEqual(evaluations_since_best({100: 0.5, 200: 0.4}), 0)
        self.assertEqual(evaluations_since_best({100: 0.5, 200: 0.4, 300: 0.41, 400: 0.42, 500: 0.40}), 3)
        self.assertEqual(evaluations_since_best({100: 0.5, 200: math.nan}), 1)

    def test_best_steps_ignore_broken_evaluations(self):
        self.assertEqual(best_steps({100: 0.5, 200: 0.3, 300: math.nan, 400: 0.4, 500: 0.6}, 3), [200, 400, 100])


if __name__ == "__main__":
    unittest.main()
