from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from datetime import date

app = FastAPI(
    title="Poultry Farm Management API",
    description="نظام إدارة مزارع الدواجن - إعداد د / محمود إسماعيل زيد (19 قسماً - 165 بنداً)",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- نماذج البيانات (Models) ---
class HouseCreate(BaseModel):
    farm_name: str
    house_name: str
    house_type: str  # مغلق / مفتوح
    area_sqm: float
    initial_birds: int
    breed: str
    start_date: date

class DailyRecordCreate(BaseModel):
    house_id: int
    age_days: int
    mortality: int
    culls: int = 0
    feed_kg: float
    water_liters: float
    temp_min: float
    temp_max: float
    humidity_pct: float
    ammonia_ppm: float = 0.0
    avg_weight_g: float

class VaccinationCreate(BaseModel):
    house_id: int
    vaccine_name: str
    method: str
    withdrawal_days: int = 0
    scheduled_date: date

class InventoryItem(BaseModel):
    name: str
    category: str
    quantity: float
    unit: str
    unit_cost: float

# --- قاعدة بيانات مؤقتة في الذاكرة للتشغيل الفوري ---
houses_db = [
    {"id": 1, "farm_name": "مزرعة الأمل", "house_name": "عنبر 1", "house_type": "مغلق", "area_sqm": 1000, "initial_birds": 15000, "breed": "روص 308", "start_date": "2026-11-10"}
]
daily_logs_db = [
    {"id": 1, "house_id": 1, "age_days": 23, "mortality": 8, "culls": 2, "feed_kg": 1850, "water_liters": 3400, "temp_min": 23.5, "temp_max": 25.0, "humidity_pct": 60, "ammonia_ppm": 12, "avg_weight_g": 1120}
]
vaccines_db = [
    {"id": 1, "house_id": 1, "vaccine_name": "نيوكاسل لاسوتا", "method": "مياه شرب", "withdrawal_days": 0, "scheduled_date": "2026-12-05"}
]
inventory_db = [
    {"id": 1, "name": "علف بادي 23%", "category": "أعلاف", "quantity": 12.5, "unit": "طن", "unit_cost": 21500},
    {"id": 2, "name": "علف نامي 21%", "category": "أعلاف", "quantity": 18.0, "unit": "طن", "unit_cost": 21000}
]

# --- حساب المؤشرات الحيوية (FCR & EPEF) ---
def calculate_kpis(house: dict, logs: list):
    total_mort = sum(l["mortality"] + l["culls"] for l in logs)
    live_birds = max(house["initial_birds"] - total_mort, 0)
    livability = (live_birds / house["initial_birds"] * 100) if house["initial_birds"] else 0
    total_feed = sum(l["feed_kg"] for l in logs)
    latest_weight_kg = (logs[-1]["avg_weight_g"] / 1000.0) if logs else 0.042
    age = logs[-1]["age_days"] if logs else 1
    total_meat_kg = live_birds * latest_weight_kg
    fcr = round(total_feed / total_meat_kg, 2) if total_meat_kg > 0 else 0
    epef = round((livability * latest_weight_kg * 100) / (age * fcr), 1) if (age > 0 and fcr > 0) else 0
    return {
        "live_birds": live_birds,
        "mortality_pct": round((total_mort / house["initial_birds"]) * 100, 2),
        "fcr": fcr,
        "epef": epef,
        "avg_weight_g": logs[-1]["avg_weight_g"] if logs else 42
    }

# --- نقاط الاتصال (API Endpoints) ---
@app.get("/")
def root():
    return {"status": "online", "system": "نظام إدارة مزارع الدواجن", "author": "د / محمود إسماعيل زيد"}

@app.get("/api/dashboard")
def get_dashboard():
    summary = []
    alerts = []
    for h in houses_db:
        h_logs = [l for l in daily_logs_db if l["house_id"] == h["id"]]
        kpis = calculate_kpis(h, h_logs)
        if h_logs:
            last = h_logs[-1]
            if last["temp_max"] > 28:
                alerts.append(f"تحذير حرارة مرتفعة في {h['house_name']}: {last['temp_max']}°C")
            if last["ammonia_ppm"] > 20:
                alerts.append(f"تنبيه ارتفاع الأمونيا في {h['house_name']}: {last['ammonia_ppm']} ppm")
        summary.append({**h, **kpis})
    return {"houses": summary, "alerts": alerts, "inventory": inventory_db, "vaccines": vaccines_db}

@app.post("/api/houses")
def add_house(house: HouseCreate):
    new_item = {"id": len(houses_db) + 1, **house.dict()}
    houses_db.append(new_item)
    return new_item

@app.post("/api/daily-logs")
def add_daily_log(log: DailyRecordCreate):
    new_log = {"id": len(daily_logs_db) + 1, **log.dict()}
    daily_logs_db.append(new_log)
    return new_log

@app.post("/api/vaccinations")
def add_vaccination(vac: VaccinationCreate):
    new_vac = {"id": len(vaccines_db) + 1, **vac.dict()}
    vaccines_db.append(new_vac)
    return new_vac

@app.post("/api/inventory")
def add_inventory(item: InventoryItem):
    new_inv = {"id": len(inventory_db) + 1, **item.dict()}
    inventory_db.append(new_inv)
    return new_inv
