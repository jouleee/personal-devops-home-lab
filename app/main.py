from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Inventory Management API", version="0.1.0")

items = {}

class ItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    quantity: int = Field(ge=0)

@app.get("/")
def root():
    return {"message": "Inventory Management API"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.get("/items")
def get_items():
    return list(items.values())

@app.post("/items", status_code=201)
def create_item(item: ItemCreate):
    item_id = len(items) + 1

    new_item = {
        "id": item_id,
        "name": item.name,
        "quantity": item.quantity
    }

    items[item_id] = new_item

    return new_item

@app.get("/items/{item_id}")
def get_item(item_id: int):
    if item_id not in items:
        raise HTTPException(
            status_code=404,
            detail="Item not found"
        )

    return items[item_id]