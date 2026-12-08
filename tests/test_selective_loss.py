"""The 4 GB optimization must preserve loss AND gradients, including mixed masks and padding."""
import pytest

torch = pytest.importorskip("torch")
from transformers import Qwen3Config, Qwen3ForCausalLM
from labkit.train import selective_causal_loss


def test_selective_loss_matches_full_loss_and_gradients():
    torch.manual_seed(21)
    model = Qwen3ForCausalLM(Qwen3Config(
        vocab_size=41, hidden_size=32, intermediate_size=48, num_hidden_layers=1,
        num_attention_heads=2, num_key_value_heads=1, head_dim=16, attention_dropout=0.0,
    )).eval()
    ids = torch.randint(1, 41, (2, 8))
    labels = ids.clone()
    labels[0, :5] = -100
    labels[1, :2] = -100
    labels[1, 6:] = -100
    attention = torch.ones_like(ids)
    attention[1, 6:] = 0
    inputs = dict(input_ids=ids, attention_mask=attention, labels=labels)
    full = model(**inputs).loss
    full.backward()
    gradients = {n: p.grad.clone() for n, p in model.named_parameters() if p.grad is not None}
    model.zero_grad()
    selected, _ = selective_causal_loss(model, inputs)
    selected.backward()
    torch.testing.assert_close(selected, full)
    for name, parameter in model.named_parameters():
        if name in gradients:
            torch.testing.assert_close(parameter.grad, gradients[name], atol=1e-6, rtol=1e-4)
    assert "labels" in inputs


def test_selective_loss_rejects_empty_supervision():
    with pytest.raises(ValueError, match="no supervised"):
        selective_causal_loss(None, {"labels": torch.full((1, 3), -100)})
