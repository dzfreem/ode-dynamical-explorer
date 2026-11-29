from sqlalchemy import Column, Integer, String, JSON
from app.database import Base

class SavedSystem(Base):
    __tablename__ = "saved systems"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(String, nullable=True)
    dx_dt = Column(String, nullable=False)
    dy_dt = Column(String, nullable=False)
    default_params = Column(JSON, nullable=False, default=dict)
    default_initial = Column(JSON, nullable=False, default=lambda: [1.0, 1.0])
    x_range = Column(JSON, nullable=False, default=lambda: [-5.0, 5.0])
    y_range = Column(JSON, nullable=False, default=lambda: [-5.0, 5.0])