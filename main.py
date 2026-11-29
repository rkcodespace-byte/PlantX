
from contextlib import asynccontextmanager
from datetime import date, datetime

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import Date, DateTime

from database import (
    get_db, create_tables,
    Farmer, Crop, Land, Cultivation,
    WeatherRecord, Inventory, MarketPrice
)

from core import (
    validate_data,
    production_analysis,
    yield_analysis,
    seasonal_analysis,
    weather_analysis,
    market_analysis,
    get_weather,
    get_data_sources,
    create_report
)


# ==========================================
# 1. APPLICATION CONFIGURATION
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(
    title="PlantX",
    description="Smart Agriculture and Crop Market Intelligence System",
    version="1.0.0",
    lifespan=lifespan
)

templates = Jinja2Templates(directory="templates")

app.mount(
    "/static",
    StaticFiles(directory="static"),
    name="static"
)


# ==========================================
# 2. DATABASE MODEL MAPPING
# ==========================================

MODELS = {
    "farmers": Farmer,
    "crops": Crop,
    "lands": Land,
    "cultivations": Cultivation,
    "weather": WeatherRecord,
    "inventory": Inventory,
    "market": MarketPrice
}


def get_model(resource):
    model = MODELS.get(resource)

    if model is None:
        raise HTTPException(
            status_code=404,
            detail="Resource not found"
        )

    return model


def serialize_record(record):
    result = {}

    for column in record.__table__.columns:
        value = getattr(record, column.name)

        if hasattr(value, "isoformat"):
            value = value.isoformat()

        result[column.name] = value

    return result


def prepare_data(model, data):
    allowed = {
        column.name: column
        for column in model.__table__.columns
    }

    result = {}

    for key, value in data.items():
        if key not in allowed or key == "id":
            continue

        column_type = allowed[key].type

        if value is not None and isinstance(column_type, DateTime):
            if isinstance(value, str):
                value = datetime.fromisoformat(value)

        elif value is not None and isinstance(column_type, Date):
            if isinstance(value, str):
                value = date.fromisoformat(value)

        result[key] = value

    return result


# ==========================================
# 3. HOME PAGE - CORRECTED
# ==========================================

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"request": request}
    )


# ==========================================
# 4. DASHBOARD
# ==========================================

@app.get("/api/dashboard/summary")
def dashboard(db: Session = Depends(get_db)):

    farmers = db.query(Farmer).count()
    crops = db.query(Crop).count()
    lands = db.query(Land).all()
    cultivations = db.query(Cultivation).all()
    inventory = db.query(Inventory).all()

    total_production = sum(
        float(item.actual_production or 0)
        for item in cultivations
    )

    total_land = sum(
        float(item.area_acres or 0)
        for item in lands
    )

    total_inventory = sum(
        float(item.quantity or 0)
        for item in inventory
    )

    return {
        "farmers": farmers,
        "crops": crops,
        "lands": len(lands),
        "cultivations": len(cultivations),
        "total_land_acres": round(total_land, 2),
        "total_production": round(total_production, 2),
        "total_inventory": round(total_inventory, 2)
    }


# ==========================================
# 5. ANALYTICS
# ==========================================

@app.get("/api/analytics/production")
def production(db: Session = Depends(get_db)):
    return production_analysis(db.query(Cultivation).all())


@app.get("/api/analytics/yield")
def yield_data(db: Session = Depends(get_db)):
    return yield_analysis(db.query(Cultivation).all())


@app.get("/api/analytics/seasonal")
def seasonal(db: Session = Depends(get_db)):
    return seasonal_analysis(db.query(Cultivation).all())


@app.get("/api/analytics/weather")
def weather_analytics(db: Session = Depends(get_db)):
    return weather_analysis(db.query(WeatherRecord).all())


@app.get("/api/analytics/market-prices")
def market_analytics(db: Session = Depends(get_db)):
    return market_analysis(db.query(MarketPrice).all())


# ==========================================
# 6. WEATHER AND DATA SOURCES
# ==========================================

@app.get("/api/data-sources/weather")
def live_weather(latitude: float, longitude: float):
    try:
        return get_weather(latitude, longitude)
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error))


@app.get("/api/data-sources/markets")
def market_sources():
    return get_data_sources()


# ==========================================
# 7. CREATE RECORD
# ==========================================

@app.post("/api/{resource}")
@app.post("/api/{resource}/")
def create_record(
    resource: str,
    data: dict,
    db: Session = Depends(get_db)
):
    model = get_model(resource)

    errors = validate_data(data)

    if errors:
        raise HTTPException(status_code=422, detail=errors)

    try:
        record = model(**prepare_data(model, data))
        db.add(record)
        db.commit()
        db.refresh(record)

        return {
            "message": "Record created successfully",
            "data": serialize_record(record)
        }

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Duplicate or invalid database record"
        )

    except (TypeError, ValueError) as error:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(error))


# ==========================================
# 8. GET ALL RECORDS
# ==========================================

@app.get("/api/{resource}")
@app.get("/api/{resource}/")
def get_records(
    resource: str,
    db: Session = Depends(get_db)
):
    model = get_model(resource)
    records = db.query(model).all()

    return [serialize_record(record) for record in records]


# ==========================================
# 9. GET SINGLE RECORD
# ==========================================

@app.get("/api/{resource}/{record_id}")
def get_record(
    resource: str,
    record_id: int,
    db: Session = Depends(get_db)
):
    model = get_model(resource)

    record = db.query(model).filter(
        model.id == record_id
    ).first()

    if not record:
        raise HTTPException(status_code=404, detail="Record not found")

    return serialize_record(record)


# ==========================================
# 10. UPDATE RECORD
# ==========================================

@app.put("/api/{resource}/{record_id}")
def update_record(
    resource: str,
    record_id: int,
    data: dict,
    db: Session = Depends(get_db)
):
    model = get_model(resource)

    record = db.query(model).filter(
        model.id == record_id
    ).first()

    if not record:
        raise HTTPException(status_code=404, detail="Record not found")

    errors = validate_data(data)

    if errors:
        raise HTTPException(status_code=422, detail=errors)

    try:
        values = prepare_data(model, data)

        for key, value in values.items():
            setattr(record, key, value)

        db.commit()
        db.refresh(record)

        return {
            "message": "Record updated successfully",
            "data": serialize_record(record)
        }

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Duplicate or invalid database record"
        )

    except (TypeError, ValueError) as error:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(error))


# ==========================================
# 11. DELETE RECORD
# ==========================================

@app.delete("/api/{resource}/{record_id}")
def delete_record(
    resource: str,
    record_id: int,
    db: Session = Depends(get_db)
):
    model = get_model(resource)

    record = db.query(model).filter(
        model.id == record_id
    ).first()

    if not record:
        raise HTTPException(status_code=404, detail="Record not found")

    try:
        db.delete(record)
        db.commit()

        return {"message": "Record deleted successfully"}

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Cannot delete this record because other records depend on it"
        )


# ==========================================
# 12. REPORT GENERATION
# ==========================================

@app.get("/api/reports/{report_type}/{report_format}")
def download_report(
    report_type: str,
    report_format: str,
    db: Session = Depends(get_db)
):
    model = get_model(report_type)

    if report_format not in ["json", "csv", "txt", "binary"]:
        raise HTTPException(
            status_code=400,
            detail="Unsupported report format"
        )

    records = db.query(model).all()

    content, media_type = create_report(records, report_format)

    filename = f"plantx_{report_type}.{report_format}"

    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )


# ==========================================
# 13. HEALTH CHECK
# ==========================================

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "application": "PlantX",
        "version": "1.0.0"
    }


@app.get("/api")
def api_info():
    return {
        "application": "PlantX",
        "message": "Smart Agriculture API is running",
        "documentation": "/docs"
    }
