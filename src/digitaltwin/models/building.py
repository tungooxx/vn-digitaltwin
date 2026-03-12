"""Building and Floor ORM models."""

from sqlalchemy import Column, Integer, Float, String, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship

from digitaltwin.models.database import Base


class Building(Base):
    __tablename__ = "buildings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), default="")
    city = Column(String(100), nullable=False, index=True)
    district = Column(String(100), nullable=False, index=True)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    height = Column(Float, default=10.0)  # meters
    floors = Column(Integer, default=3)
    building_type = Column(String(50), default="residential")
    footprint_geojson = Column(JSON, nullable=False)  # GeoJSON Polygon geometry
    ground_elevation = Column(Float, default=5.0)  # meters above sea level
    usd_path = Column(String(500), default="")
    gltf_path = Column(String(500), default="")
    osm_id = Column(String(50), default="", index=True)

    floor_records = relationship("Floor", back_populates="building", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Building {self.id} {self.name} ({self.city}/{self.district})>"


class Floor(Base):
    __tablename__ = "floors"

    id = Column(Integer, primary_key=True, autoincrement=True)
    building_id = Column(Integer, ForeignKey("buildings.id"), nullable=False)
    level = Column(Integer, nullable=False)  # 0=ground, 1=first, -1=basement
    area_sqm = Column(Float, default=0.0)
    usage = Column(String(100), default="general")  # residential, commercial, office, parking

    building = relationship("Building", back_populates="floor_records")
