import numpy as np
import sympy as sp
from scipy.integrate import solve_ivp
from sympy.parsing.sympy_parser import (
    parse_expr,
    standard_transformations,
    implicit_multiplication_application,
    convert_xor,
)

# Allow standard math notation like "2x" or "x^2" to be parsed safely
TRANSFORMATIONS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

# Whitelist of allowed mathematical functions and constants
SAFE_MATH_ENV = {
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "exp": sp.exp,
    "log": sp.log,
    "sqrt": sp.sqrt,
    "abs": sp.Abs,
    "pi": sp.pi,
    "e": sp.E,
}

def parse_ode_system(dx_str: str, dy_str: str, param_names: list[str]):
    """ Safely parses string expressions into SymPy expressions and symbol objects."""
    # Create symbols for x, y, and parameters
    x, y = sp.symbols("x y", real=True)
    params = {name: sp.Symbol(name, real=True) for name in param_names}

    local_dict = {"x": x, "y": y, **params, **SAFE_MATH_ENV}

    try:
        dx_expr = parse_expr(dx_str, local_dict=local_dict, transformations=TRANSFORMATIONS)
        dy_expr = parse_expr(dy_str, local_dict=local_dict, transformations=TRANSFORMATIONS)
    except Exception as exc:
        raise ValueError(f"Invalid mathematical expression: {exc}") from exc

    # Ensure no unauthorized free symbols exist in the expressions
    allowed_symbols = {x, y, *params.values()}
    unknown_symbols = (dx_expr.free_symbols | dy_expr.free_symbols) - allowed_symbols
    if unknown_symbols: 
        raise ValueError(f"Unknown symbols in expressions: {', '.join(map(str, unknown_symbols))}")

    return x, y, params, dx_expr, dy_expr

def simulate_system(
    dx_str: str,
    dy_str: str,
    params_dict: dict[str, float],
    initial_state: tuple[float, float],
    t_span: tuple[float, float] = (0.0, 20.0),
    num_points: int = 500,
) -> dict:
    """Numerically integrates the 2d ODE system using RK45."""
    x, y, params, dx_expr, dy_expr = parse_ode_system(dx_str, dy_str, list(params_dict.keys()))

    # Substitute parameter values into expressions
    subs_map = {params[k]: v for k, v in params_dict.items()}
    dx_sub = dx_expr.subs(subs_map)
    dy_sub = dy_expr.subs(subs_map)

    # Compile to fast numerical functions
    f_dx = sp.lambdify((x, y), dx_sub, modules="numpy")
    f_dy = sp.lambdify((x, y), dy_sub, modules="numpy")

    def rhs(_t, state):
        curr_x, curr_y = state
        return [float(f_dx(curr_x, curr_y)), float(f_dy(curr_x, curr_y))]

    t_eval = np.linspace(t_span[0], t_span[1], num_points)
    sol = solve_ivp(rhs, t_span, initial_state, t_eval= t_eval, method="RK45", rtol= 1e-6, atol= 1e-9)

    if not sol.success: 
        raise RuntimeError(f"ODE solver failed: {sol.message}")

    return {
        "t": sol.t.tolist(),
        "x": sol.y[0].tolist(),
        "y": sol.y[1].tolist(),
    }

def compute_vector_field(
    dx_str: str,
    dy_str: str,
    params_dict: dict[str, float],
    x_range: tuple[float, float] = (-5.0, 5.0),
    y_range: tuple[float, float] = (-5.0, 5.0),
    grid_size: int = 20,
) -> dict:
    """Generates a 2d grid of direction vectors (dx/dt, dy/dt) and their magnitudes."""
    x, y, params, dx_expr, dy_expr = parse_ode_system(dx_str, dy_str, list(params_dict.keys()))

    # Substitute parameter values into expressions
    subs_map = {params[k]: v for k, v in params_dict.items()}
    f_dx = sp.lambdify((x,y), dx_expr.subs(subs_map), modules="numpy")
    f_dy = sp.lambdify((x,y), dy_expr.subs(subs_map), modules="numpy")

    xs= np.linspace(x_range[0], x_range[1], grid_size)
    ys= np.linspace(y_range[0], y_range[1], grid_size)
    X, Y = np.meshgrid(xs, ys)

    # Broadcast scalar outputs if an equation is constant (e.g., dx/dt = 1)
    U = np.broadcast_to(np.asarray(f_dx(X, Y), dtype=float), X.shape)
    V = np.broadcast_to(np.asarray(f_dy(X, Y), dtype=float), Y.shape)
    magnitude = np.hypot(U, V)

    return {
        "X": X.tolist(),
        "Y": Y.tolist(),
        "U": U.tolist(),
        "V": V.tolist(),
        "magnitude": magnitude.tolist(),
    }

def analyze_equilibria(dx_str: str, dy_str: str, params_dict: dict[str, float]) -> list[dict]:
    """Finds real equilibrium points and classifies local stability via Jacobian eigenvalues."""
    x, y, params, dx_expr, dy_expr = parse_ode_system(dx_str, dy_str, list(params_dict.keys()))

    subs_map = {params[k]: v for k, v in params_dict.items()}
    dx_sub = dx_expr.subs(subs_map)
    dy_sub = dy_expr.subs(subs_map)

    # Compute symbolic Jacobian matrix
    J = sp.Matrix([dx_sub, dy_sub]).jacobian([x, y])

    # Solve dx/dt = 0 and dy/dt = 0
    solutions = sp.solve([dx_sub, dy_sub], [x, y], dict=True)
    results = []

    for sol in solutions:
        # Filter out complex equilibria
        if not (sol[x].is_real and sol[y].is_real):
            continue

        x_val = float(sol[x].evalf())
        y_val = float(sol[y].evalf())

        J_at_eq = J.subs({x: sol[x], y:sol[y]})
        eigenvals = [complex(ev.evalf()) for ev in J_at_eq.eigenvals().keys()]

        classification = _classify_eigenvalues(eigenvals)
        results.append({
            "x": x_val,
            "y": y_val,
            "eigenvalues": [{"real": ev.real, "imag": ev.imag} for ev in eigenvals],
            "classification": classification,
        })

    return results

def _classify_eigenvalues(eigenvals: list[complex]) -> str:
    """Classifies a 2D fixed point from its Jacobian eigenvalues."""
    if len(eigenvals) == 1:
        # Repeated eigenvalue
        r = eigenvals[0].real
        if np.isclose(r, 0.0, atol=1e-7):
            return "Non-isolated / Degenerate"
        return "Stable Degenerate Node" if r < 0 else "Unstable Degenerate Node"

    l1, l2 = eigenvals[0], eigenvals[1]
    r1, r2 = l1.real, l2.real
    im1 = l1.imag

    if not np.isclose(im1, 0.0, atol=1e-7):
        if np.isclose(r1, 0.0, atol=1e-7):
            return "Center (Linearly Neutral)"
        return "Stable Spiral (Focus)" if r1 < 0 else "Unstable Spiral (Focus)"
        
    if np.isclose(r1, 0.0, atol=1e-7) or np.isclose(r2, 0.0, atol=1e-7):
        return "Non-hyperbolic Equilibrium"
    if r1 * r2 < 0:
        return "Saddle Point"
    return "Stable Node" if r1 < 0 else "Unstable Node"