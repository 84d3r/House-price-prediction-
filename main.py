from fastapi import FastAPI
import pickle
import numpy as np
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

with open('house_price_model.pkl', 'rb') as f:
    model = pickle.load(f)
app = FastAPI(title="House Price Prediction API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class HouseFeatures(BaseModel):
    bedrooms: int
    size : float

class MultipleHouses(BaseModel):
    houses: list[HouseFeatures]

@app.get("/")
def home():
    return {"message": "Welcome to the House Price Prediction API!"}
@app.post("/predict")
def predict_price(features: HouseFeatures):
    input_data = np.array([[features.size, features.bedrooms]])
    predicted_price = model.predict(input_data)[0]
    return {"predicted_price": float(predicted_price)}

@app.post("/predict_batch")
def predict_price_batch(data:MultipleHouses):
    input_data = [[house.size, house.bedrooms] for house in data.houses]
    predicted_prices = model.predict(input_data)
    return {"predicted_prices": predicted_prices.tolist()}