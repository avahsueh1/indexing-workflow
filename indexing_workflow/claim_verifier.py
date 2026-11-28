"""Pinned local NLI scores; never a claim of calibrated factual certainty."""
import hashlib
import time
import numpy as np

class NLIVerifier:
    def __init__(self, config):
        import torch
        from transformers import AutoTokenizer, AutoModelForSequenceClassification
        self.torch, self.config = torch, config
        torch.set_num_threads(2)
        self.tokenizer = AutoTokenizer.from_pretrained(config["nli_model"], revision=config["nli_revision"], trust_remote_code=False)
        self.model = AutoModelForSequenceClassification.from_pretrained(config["nli_model"], revision=config["nli_revision"], trust_remote_code=False)
        self.model.eval()
        self.labels = {int(i): str(label).lower() for i, label in self.model.config.id2label.items()}
        if set(self.labels.values()) != {"entailment", "contradiction", "neutral"}:
            raise ValueError("Unexpected NLI label mapping")
        self.cache, self.model_pairs, self.model_seconds = {}, 0, 0.0

    def score(self, pairs):
        missing = list(dict.fromkeys(tuple(p) for p in pairs if tuple(p) not in self.cache))
        accepted = []
        for pair in missing:
            length = len(self.tokenizer(pair[0], pair[1], truncation=False)["input_ids"])
            if length > 512:
                self.cache[pair] = {"assessment": "not_assessed", "reason": "pair_exceeds_512_tokens", "tokens": length}
            else:
                accepted.append(pair)
        started = time.perf_counter()
        for offset in range(0, len(accepted), 16):
            batch = accepted[offset:offset+16]
            features = self.tokenizer([p[0] for p in batch], [p[1] for p in batch], padding=True, truncation=False, return_tensors="pt")
            with self.torch.inference_mode():
                probabilities = self.model(**features).logits.softmax(dim=-1).cpu().numpy()
            if not np.isfinite(probabilities).all():
                raise ValueError("Nonfinite NLI scores")
            for pair, probs in zip(batch, probabilities):
                self.cache[pair] = {"assessment": "model_scored", **{self.labels[i]: float(p) for i, p in enumerate(probs)}}
        self.model_pairs += len(accepted)
        self.model_seconds += time.perf_counter() - started
        return [self.cache[tuple(p)] for p in pairs]

def decision(scores, threshold):
    if scores.get("assessment") != "model_scored":
        return "insufficient_evidence"
    if scores["entailment"] >= threshold:
        return "supported"
    if scores["contradiction"] >= threshold:
        return "refuted"
    return "insufficient_evidence"

def summarize_decisions(decisions):
    positive, negative = "supported" in decisions, "refuted" in decisions
    return "conflicting" if positive and negative else "supported" if positive else "refuted" if negative else "insufficient_evidence"
