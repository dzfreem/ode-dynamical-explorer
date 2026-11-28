import numpy as np
from app.math_engine import simulate_system, analyze_equilibria, compute_vector_field

def test_lotka_volterra_equilibria():
    # dx/dt = alpha*x - beta*x*y, dy/dt = delta*x*y - gamma*y
    dx = "alpha*x - beta*x*y"
    dy = "delta*x*y - gamma*y"
    params = {"alpha": 1.0, "beta": 0.5, "delta": 0.5, "gamma": 2.0}

    eqs = analyze_equilibria(dx, dy, params)
    assert len(eqs) == 2

    # Origin (0,0) should be a Saddle Point
    origin = next(e for e in eqs if np.isclose(e["x"], 0.0))
    assert origin["classification"] == "Saddle Point"

    # Coexistence equilibrium (gamma/delta, alpha/beta) = (4.0, 2.0) should be a Center
    coexist = next(e for e in eqs if np.isclose(e["x"], 4.0))
    assert np.isclose(coexist["y"], 2.0)
    assert coexist["classification"] == "Center (Linearly Neutral)"

def test_harmonic_oscillator_simulation():
    # Simple harmonic oscillator: dx/dt = y, dy/dt = -x, starting at (1,0) -> x(t) = cos(t)
    res = simulate_system("y", "-x", {}, initial_state=(1.0, 0.0), t_span=(0.0, np.pi), num_points=100)
    assert np.isclose(res["x"][-1], -1.0, atol=1e-4)
    assert np.isclose(res["y"][-1], 0.0, atol=1e-4)

def test_vector_field_shape():
    vf = compute_vector_field("y", "-x", {}, grid_size=10)
    assert len(vf["X"]) == 10
    assert len(vf["X"][0]) == 10