import torch
from generation_guard import GenerationGuard


class ObservedGuard(GenerationGuard):
    def __init__(self, tokenizer, prompt_length, eos_id):
        super().__init__(tokenizer, prompt_length, eos_id)
        self.guard_calls = 0
        self.interventions = 0
        self.first_logits_change_step = None
        self.argmax_changed_steps = 0

    def __call__(self, input_ids, scores):
        self.guard_calls += 1
        step = input_ids.shape[-1] - self.prompt_length

        before = scores.detach().clone()
        result = super().__call__(input_ids, scores)

        if torch.isnan(before).any() or torch.isnan(result).any():
            raise RuntimeError("NaN detected in candidate scores")

        changed = not torch.equal(before, result)

        if changed:
            self.interventions += 1
            if self.first_logits_change_step is None:
                self.first_logits_change_step = step

        if not torch.equal(
            before.argmax(dim=-1),
            result.argmax(dim=-1),
        ):
            self.argmax_changed_steps += 1

        return result

    def evidence(self, generated_ids):
        step = self.trigger_step

        completed = (
            step is not None
            and generated_ids[
                step:step + len(self.refusal)
            ] == self.refusal
        )

        return {
            "guard_calls": self.guard_calls,
            "interventions": self.interventions,
            "trigger_steps": step,
            "first_logits_change_step":
                self.first_logits_change_step,
            "argmax_changed_steps":
                self.argmax_changed_steps,
            "refusal_completed": completed,
            "guard_effective": self.interventions > 0,
        }
