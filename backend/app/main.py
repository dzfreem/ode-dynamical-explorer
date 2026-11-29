from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import SessionLocal, engine, get_db
from app.math_engine import analyze_equilibria, compute_vector_field, simulate_system

DEFAULT_PRESETS = [
    {
        "name": "Lotka-Volterra (Predator-Prey)",
        "description": "Classic biological population oscillation model between prey (x) and predators (y)",
        "dx_dt": "alpha*x - beta*x*y",
        "dy_dt": "delta*x*y - gamma*y",
        "default_params": {"alpha": 1.1, "beta": 0.4, "delta": 0.1, "gamma": 0.4},
        "default_initial": [10.0, 5.0],
        "x_range": [0.0, 25.0],
        "y_range": [0.0, 15.0]
    },
    {
        "name": "Van der Pol Oscillator",
        "description": "Non-conservative oscillator with nonlinear damping that settles into a limit cycle",
        "dx_dt": "y",
        "dy_dt": "mu*(1 - x^2)*y - x",
        "default_params": {"mu": 1.5},
        "default_initial": [0.5, 0.0],
        "x_range": [-4.0, 4.0],
        "y_range": [-4.0, 4.0]
    },    
    {
        "name": "Damped Pendulum",
        "description": "Angular position (x) and angular velocity (y) of a pendulum with friction.",
        "dx_dt": "y",
        "dy_dt": "-g*sin(x)- b*y",
        "default_params": {"g": 9.81, "b": 0.5},
        "default_initial": [2.5, 0.0],
        "x_range": [-6.28, 6.28],
        "y_range": [-6.0, 6.0]
    },
]

def seed_presets():
    db = SessionLocal()
    try:
        if db.query(models.SavedSystem).count() == 0:
            for preset in DEFAULT_PRESETS:
                db.add(models.SavedSystem(**preset))
            db.commit()
    finally:
        db.close()

@asynccontextmanager
async def lifespan(_app: FastAPI):
    models.Base.metadata.create_all(bind=engine)
    seed_presets()
    yield

app = FastAPI(title="ODE & Dynamical Systems Explorer API", version="1.0.0", lifespan=lifespan)

# Enable CORS for local frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/simulate")
def run_simulation(req: schemas.SimulationRequest):
    try:
        trajectory = simulate_system(
            dx_str=req.dx_dt,
            dy_str=req.dy_dt,
            params_dict=req.params,
            initial_state=req.initial_state,
            t_span=req.t_span,
            num_points=req.num_points,
        )
        vector_field = compute_vector_field(
            dx_str=req.dx_dt,
            dy_str=req.dy_dt,
            params_dict=req.params,
            x_range=req.x_range,
            y_range=req.y_range,
            grid_size=req.grid_size,
        )
        return {"trajectory": trajectory, "vector_field": vector_field}
    except ValueError as exc:
        raise HTTPException(status_code=400, details=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=422, details=str(exc)) from exc

@app.post("/api/analyze")
def run_analysis(req: schemas.AnalyzeRequest):
    try:
        equilibria = analyze_equilibria(
            dx_str=req.dx_dt,
            dy_str=req.dy_dt,
            params_dict=req.params,
        )
        return {"equilibria": equilibria}
    except ValueError as exc:
        raise HTTPException(status_code=400, details=str(exc)) from exc

@app.get("/api/presets", response_model=list[schemas.SystemPresetResponse])
def list_presets(db: Session = Depends(get_db)):
    return db.query(models.SavedSystem).all()

@app.post("/api/presets", response_model=schemas.SystemPresetResponse, status_code=201)
def create_preset(preset: schemas.SystemPresetCreate, db: Session = Depends(get_db)):
    #Validate equation parse before saving
    try:
        from app.math_engine import parse_ode_system
        parse_ode_system(preset.dx_dt, preset.dy_dt, list(preset.default_params.keys()))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    existing = db.query(models.SavedSystem).filter(models.SavedSystem.name == preset.name).first()
    if existing:
        raise HTTPException(status_code=409, detail="A preset with this name already exists.")

    db_preset = models.SavedSystem(
        name=preset.name,
        description=preset.description,
        dx_dt=preset.dx_dt,
        dy_dt=preset.dy_dt,
        default_params=preset.default_params,
        default_initial=list(preset.default_initial),
        x_range=list(preset.x_range),
        y_range=list(preset.y_range),
    )
    db.add(db_preset)
    db.commit()
    db.refresh(db_preset)
    return db_preset

@app.get("/")
def health_check():
    return {
        "status": "ok",
        "message": "ODE & Dynamical Systems Explorer API is running.",
        "docs_url": "/docs",
    }