
from datetime import date, datetime

from sqlalchemy import (
    create_engine, Column, Integer, String, Float,
    Date, DateTime, ForeignKey
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

# Database configuration
DATABASE_URL = "sqlite:///./plantx.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


# 1. Farmer
class Farmer(Base):
    __tablename__ = "farmers"

    id = Column(Integer, primary_key=True, index=True)
    farmer_code = Column(String(20), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    phone = Column(String(10), nullable=False)
    email = Column(String(120))
    address = Column(String(250))
    village = Column(String(100))
    district = Column(String(100))
    state = Column(String(100))

    lands = relationship("Land", back_populates="farmer")
    cultivations = relationship("Cultivation", back_populates="farmer")
    inventory = relationship("Inventory", back_populates="farmer")


# 2. Crop
class Crop(Base):
    __tablename__ = "crops"

    id = Column(Integer, primary_key=True, index=True)
    crop_code = Column(String(20), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    category = Column(String(80))
    variety = Column(String(100))
    duration_days = Column(Integer)

    cultivations = relationship("Cultivation", back_populates="crop")
    inventory = relationship("Inventory", back_populates="crop")
    market_prices = relationship("MarketPrice", back_populates="crop")


# 3. Land
class Land(Base):
    __tablename__ = "lands"

    id = Column(Integer, primary_key=True, index=True)
    land_code = Column(String(20), unique=True, nullable=False)
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False)
    area_acres = Column(Float, nullable=False)
    soil_type = Column(String(80))
    irrigation_type = Column(String(80))
    location = Column(String(200))

    farmer = relationship("Farmer", back_populates="lands")
    cultivations = relationship("Cultivation", back_populates="land")


# 4. Cultivation
class Cultivation(Base):
    __tablename__ = "cultivations"

    id = Column(Integer, primary_key=True, index=True)
    cultivation_code = Column(String(20), unique=True, nullable=False)
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False)
    land_id = Column(Integer, ForeignKey("lands.id"), nullable=False)
    crop_id = Column(Integer, ForeignKey("crops.id"), nullable=False)
    season = Column(String(50))
    sowing_date = Column(Date)
    harvest_date = Column(Date)
    expected_production = Column(Float, default=0)
    actual_production = Column(Float, default=0)
    yield_per_acre = Column(Float, default=0)
    status = Column(String(50), default="Growing")

    farmer = relationship("Farmer", back_populates="cultivations")
    land = relationship("Land", back_populates="cultivations")
    crop = relationship("Crop", back_populates="cultivations")


# 5. Weather
class WeatherRecord(Base):
    __tablename__ = "weather_records"

    id = Column(Integer, primary_key=True, index=True)
    record_date = Column(Date, nullable=False)
    location = Column(String(150))
    temperature = Column(Float)
    rainfall = Column(Float)
    humidity = Column(Float)
    soil_type = Column(String(80))
    soil_moisture = Column(Float)


# 6. Inventory
class Inventory(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)
    inventory_code = Column(String(20), unique=True, nullable=False)
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False)
    crop_id = Column(Integer, ForeignKey("crops.id"), nullable=False)
    quantity = Column(Float, nullable=False)
    unit = Column(String(30), default="kg")
    storage_location = Column(String(150))
    updated_at = Column(DateTime, default=datetime.utcnow)

    farmer = relationship("Farmer", back_populates="inventory")
    crop = relationship("Crop", back_populates="inventory")


# 7. Market Price
class MarketPrice(Base):
    __tablename__ = "market_prices"

    id = Column(Integer, primary_key=True, index=True)
    market_code = Column(String(20), nullable=False)
    crop_id = Column(Integer, ForeignKey("crops.id"), nullable=False)
    market_name = Column(String(120), nullable=False)
    district = Column(String(100))
    price_date = Column(Date, nullable=False)
    min_price = Column(Float)
    max_price = Column(Float)
    modal_price = Column(Float)

    crop = relationship("Crop", back_populates="market_prices")


# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Create all database tables
def create_tables():
    Base.metadata.create_all(bind=engine)
