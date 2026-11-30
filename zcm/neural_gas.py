"""Experimental ideal-gas neural surrogate; never replaces the exact law."""
import math

def evaluate(n, temperature, volume, weights):
    """SI inputs: mol, K, m³. Weights from the synthetic log-space benchmark."""
    if not all(math.isfinite(x) and x > 0 for x in (n, temperature, volume)):
        raise ValueError("Positive finite SI inputs required")
    x = [math.log(q) for q in (n, temperature, volume)]
    exact = 8.31446261815324 * n * temperature / volume
    if any(abs(q) > 1 for q in x):
        return {"pressure_pa": exact, "status": "calculated", "neural_pressure_pa": None}
    h = [math.tanh(sum(x[i]*weights["w"][i][j] for i in range(3))+weights["b"][j]) for j in range(16)]
    predicted = 8.31446261815324 * math.exp(sum(h[j]*weights["v"][j][0] for j in range(16))+weights["c"][0])
    return {"pressure_pa": exact, "status": "calculated", "neural_pressure_pa": predicted,
            "neural_status": "predicted", "relative_error": abs(predicted-exact)/exact}


def evaluate_trained(n, temperature, volume, model_path=None):
    """Load the archived ReLU model; exact SI law remains authoritative."""
    import json
    from pathlib import Path
    if not all(math.isfinite(q) and q > 0 for q in (n, temperature, volume)):
        raise ValueError("Positive finite SI inputs required")
    exact = 8.31446261815324 * n * temperature / volume
    result = {"pressure_pa": exact, "status": "calculated", "neural_pressure_pa": None}
    x = [math.log(q) for q in (n, temperature, volume)]
    if any(abs(q) > 1 for q in x):
        return result
    path = Path(model_path) if model_path else Path(__file__).resolve().parents[1] / "models" / "zcm_gas_baseline.json"
    model = json.loads(path.read_text(encoding="utf-8"))
    if model["schema"] != 1 or model["activation"] != "relu" or model["domain"] != "synthetic ideal gas log relation":
        raise ValueError("Unsupported model")
    w, v = model["weights"]
    b, c = model["biases"]
    h = [max(0.0, sum(x[i]*w[i][j] for i in range(3))+b[j]) for j in range(16)]
    predicted = 8.31446261815324 * math.exp(sum(h[j]*v[j][0] for j in range(16))+c[0])
    result.update(neural_pressure_pa=predicted, neural_status="predicted", relative_error=abs(predicted-exact)/exact)
    return result
