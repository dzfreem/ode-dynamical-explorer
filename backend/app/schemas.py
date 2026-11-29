from pydantic import BaseModel, Field

class SimulationRequest(BaseModel):
    dx_dt: str = Field(..., examples=["alpha*x - beta*x*y"])
    dy_dt: str = Field(..., examples=["delta*x*y - gamma*y"])
    params: dict[str, float] = Field(default_factory=dict, examples=[{"alpha": 1.0, "beta": 0.5, "delta": 0.5, "gamma": 2.0}])
    initial_state: tuple[float, float] = Field(default=(1.0, 1.0))
    t_span: tuple[float, float] = Field(default=(0.0, 20.0))
    num_points: int = Field(default=500, ge=10, le=5000)
    x_range: tuple[float, float] = Field(default=(-5.0, 5.0))
    y_range: tuple[float, float] = Field(default=(-5.0, 5.0))
    grid_size: int = Field(default=20, ge=5, le=50)

class AnalyzeRequest(BaseModel):
    dx_dt: str
    dy_dt: str
    params: dict[str, float] = Field(default_factory=dict)

class SystemPresetCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = None
    dx_dt: str
    dy_dt: str
    default_params: dict[str, float] = Field(default_factory=dict)
    default_initial: tuple[float, float] = (1.0, 1.0)
    x_range: tuple[float, float] = (-5.0, 5.0)
    y_range: tuple[float, float] = (-5.0, 5.0)

class SystemPresetResponse(SystemPresetCreate):
    id: int

    class Config: 
        from_attributes = True