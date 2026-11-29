
ODE & Dynamical Systems Explorer
![App Screenshot](frontend/screenshot.png)
A full-stack computational mathematics web application for simulating, visualizing, and performing linear stability analysis on 2D systems of autonomous ordinary differential equations (\(\frac{dx}{dt} = f(x, y)\), \(\frac{dy}{dt} = g(x, y)\)).
Built with a Python / FastAPI numerical and symbolic backend (SymPy, SciPy, NumPy, SQLAlchemy) and a zero-dependency HTML5 Canvas / Vanilla JavaScript frontend.

Features

• Interactive Phase Portrait Canvas: Renders normalized vector field arrows, multi-trajectory solution curves, and color-coded equilibrium markers.
• Click-to-Drop Initial Conditions: Click anywhere on the phase plane to convert screen pixel coordinates into world (x₀, y₀) state coordinates and integrate new trajectories in real time.
• Symbolic Linear Stability Analysis: Parses user-entered equations safely via a whitelisted SymPy environment, solves f(x, y) = g(x, y) = 0 analytically for fixed points, computes the symbolic Jacobian matrix \(J(x^*, y^*)\), and classifies local stability (Stable/Unstable Nodes, Spirals, Saddle Points, and Centers) from its eigenvalues.
• Adaptive Numerical Integration: Uses SciPy's Dormand-Prince Runge-Kutta (RK45) solver with uniform t_eval interpolation to generate smooth phase trajectories and synchronized x(t), y(t) time-series plots.
• Persistent Preset Library (SQLite): Ships with seeded dynamical systems (Lotka-Volterra Predator-Prey, Van der Pol Oscillator, Damped Pendulum) and lets users validate and save custom systems via REST API.

Tech Stack

• Backend: Python 3.12+, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy, SQLite
• Scientific Computing: SymPy (AST parsing & symbolic Jacobians), SciPy (solve_ivp RK45), NumPy (meshgrid, vector broadcasting)
• Frontend: HTML5 Canvas, CSS Grid/Flexbox, Vanilla JavaScript (ES6+)
• Testing: Pytest

Architecture & Project Structure

Show Code
Download diagram SVG

Local Setup & Running the App


1. Start the FastAPI Backend

bash
cd backend
python -m venv .venv

# Activate virtual environment:
# Windows (PowerShell): .\.venv\Scripts\Activate.ps1
# macOS / Linux:        source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
Use code with caution.
The API will be live at http://127.0.0.1:8000 with interactive Swagger documentation at http://127.0.0.1:8000/docs.

2. Run the Unit Tests

bash
cd backend
python -m pytest -v
Use code with caution.

3. Launch the Frontend

Open frontend/index.html using VS Code Live Server (or serve the frontend/ directory with python -m http.server 5500 from inside frontend/).

API Endpoints


Method	Endpoint	Description
GET
	/api/presets	Retrieve all seeded and user-saved ODE presets from SQLite.
POST
	/api/presets	Validate and save a new custom ODE system preset.
POST
	/api/simulate	Integrate an initial value problem (RK45) and compute a 2D vector field mesh.
POST
	/api/analyze	Solve analytically for real equilibrium points and classify Jacobian eigenvalues.
