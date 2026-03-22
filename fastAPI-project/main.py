from fastapi import FastAPI, Response
from pydantic import BaseModel, Field
from typing import Optional
import math

app = FastAPI()

# -----------------------
# Day 1 — Basic Setup
# -----------------------

@app.get("/")
def home():
    return {"message": "Welcome to QuickBite Food Delivery"}

menu = [
    {"id": 1, "name": "Margherita Pizza", "price": 250, "category": "Pizza", "is_available": True},
    {"id": 2, "name": "Pepperoni Pizza", "price": 350, "category": "Pizza", "is_available": True},
    {"id": 3, "name": "Veg Burger", "price": 120, "category": "Burger", "is_available": True},
    {"id": 4, "name": "Chicken Burger", "price": 180, "category": "Burger", "is_available": False},
    {"id": 5, "name": "Coke", "price": 50, "category": "Drink", "is_available": True},
    {"id": 6, "name": "Ice Cream", "price": 90, "category": "Dessert", "is_available": True},
]

orders = []
order_counter = 1
cart = []

# -----------------------
# Helpers (must be before use)
# -----------------------

def find_menu_item(item_id):
    for item in menu:
        if item["id"] == item_id:
            return item
    return None

def calculate_bill(price, quantity, order_type="delivery"):
    total = price * quantity
    if order_type == "delivery":
        total += 30
    return total

def filter_menu_logic(category, max_price, is_available):
    result = menu

    if category is not None:
        result = [i for i in result if i["category"].lower() == category.lower()]

    if max_price is not None:
        result = [i for i in result if i["price"] <= max_price]

    if is_available is not None:
        result = [i for i in result if i["is_available"] == is_available]

    return result

# -----------------------
# Day 1 — GET APIs
# -----------------------

@app.get("/menu")
def get_menu():
    return {"items": menu, "total": len(menu)}

@app.get("/menu/summary")
def menu_summary():
    available = sum(1 for item in menu if item["is_available"])
    unavailable = len(menu) - available
    categories = list(set(item["category"] for item in menu))
    return {
        "total_items": len(menu),
        "available": available,
        "unavailable": unavailable,
        "categories": categories
    }

# -----------------------
# Day 3 — Filter (FIXED POSITION)
# -----------------------

@app.get("/menu/filter")
def filter_menu(
    category: Optional[str] = None,
    max_price: Optional[int] = None,
    is_available: Optional[bool] = None
):
    result = filter_menu_logic(category, max_price, is_available)
    return {"items": result, "count": len(result)}

# -----------------------
# Day 6 — Search, Sort, Pagination (FIXED POSITION)
# -----------------------

@app.get("/menu/search")
def search_menu(keyword: str):
    result = [
        item for item in menu
        if keyword.lower() in item["name"].lower()
        or keyword.lower() in item["category"].lower()
    ]

    if not result:
        return {"message": "No matching items found"}

    return {"items": result, "total_found": len(result)}

@app.get("/menu/sort")
def sort_menu(sort_by: str = "price", order: str = "asc"):
    if sort_by not in ["price", "name", "category"]:
        return {"error": "Invalid sort field"}

    if order not in ["asc", "desc"]:
        return {"error": "Invalid order"}

    sorted_menu = sorted(menu, key=lambda x: x[sort_by], reverse=(order == "desc"))

    return {"sorted_by": sort_by, "order": order, "items": sorted_menu}

@app.get("/menu/page")
def paginate_menu(page: int = 1, limit: int = 3):
    start = (page - 1) * limit
    total = len(menu)
    total_pages = math.ceil(total / limit)

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": total_pages,
        "items": menu[start:start+limit]
    }

@app.get("/menu/browse")
def browse_menu(
    keyword: Optional[str] = None,
    sort_by: str = "price",
    order: str = "asc",
    page: int = 1,
    limit: int = 4
):
    result = menu

    if keyword:
        result = [
            item for item in result
            if keyword.lower() in item["name"].lower()
            or keyword.lower() in item["category"].lower()
        ]

    result = sorted(result, key=lambda x: x[sort_by], reverse=(order == "desc"))

    start = (page - 1) * limit
    total = len(result)
    total_pages = math.ceil(total / limit)

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": total_pages,
        "items": result[start:start+limit]
    }

# -----------------------
# ❗ KEEP THIS LAST (VERY IMPORTANT)
# -----------------------

@app.get("/menu/{item_id}")
def get_item(item_id: int):
    item = find_menu_item(item_id)
    if not item:
        return {"error": "Item not found"}
    return item

# -----------------------
# Orders
# -----------------------

@app.get("/orders")
def get_orders():
    return {"orders": orders, "total_orders": len(orders)}

# -----------------------
# Pydantic Models
# -----------------------

class OrderRequest(BaseModel):
    customer_name: str = Field(min_length=2)
    item_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=20)
    delivery_address: str = Field(min_length=10)
    order_type: str = "delivery"

class NewMenuItem(BaseModel):
    name: str = Field(min_length=2)
    price: int = Field(gt=0)
    category: str = Field(min_length=2)
    is_available: bool = True

class CheckoutRequest(BaseModel):
    customer_name: str
    delivery_address: str

# -----------------------
# Create Order
# -----------------------

@app.post("/orders")
def create_order(order: OrderRequest):
    global order_counter

    item = find_menu_item(order.item_id)
    if not item:
        return {"error": "Item not found"}

    if not item["is_available"]:
        return {"error": "Item not available"}

    total = calculate_bill(item["price"], order.quantity, order.order_type)

    new_order = {
        "order_id": order_counter,
        "customer_name": order.customer_name,
        "item": item["name"],
        "quantity": order.quantity,
        "total_price": total
    }

    orders.append(new_order)
    order_counter += 1

    return new_order

# -----------------------
# CRUD
# -----------------------

@app.post("/menu")
def add_menu_item(item: NewMenuItem, response: Response):
    for m in menu:
        if m["name"].lower() == item.name.lower():
            return {"error": "Item already exists"}

    new_item = item.dict()
    new_item["id"] = len(menu) + 1

    menu.append(new_item)
    response.status_code = 201
    return new_item

@app.put("/menu/{item_id}")
def update_menu(item_id: int, price: Optional[int] = None, is_available: Optional[bool] = None):
    item = find_menu_item(item_id)
    if not item:
        return {"error": "Item not found"}

    if price is not None:
        item["price"] = price
    if is_available is not None:
        item["is_available"] = is_available

    return item

@app.delete("/menu/{item_id}")
def delete_menu(item_id: int):
    item = find_menu_item(item_id)
    if not item:
        return {"error": "Item not found"}

    menu.remove(item)
    return {"message": f"{item['name']} deleted"}

# -----------------------
# Cart
# -----------------------

@app.post("/cart/add")
def add_to_cart(item_id: int, quantity: int = 1):
    item = find_menu_item(item_id)

    if not item or not item["is_available"]:
        return {"error": "Item not available"}

    for c in cart:
        if c["item_id"] == item_id:
            c["quantity"] += quantity
            return {"message": "Cart updated", "cart": cart}

    cart.append({
        "item_id": item_id,
        "name": item["name"],
        "price": item["price"],
        "quantity": quantity
    })

    return {"message": "Item added", "cart": cart}

@app.get("/cart")
def view_cart():
    total = sum(item["price"] * item["quantity"] for item in cart)
    return {"cart": cart, "grand_total": total}

@app.delete("/cart/{item_id}")
def remove_cart(item_id: int):
    for item in cart:
        if item["item_id"] == item_id:
            cart.remove(item)
            return {"message": "Item removed"}
    return {"error": "Item not in cart"}

@app.post("/cart/checkout")
def checkout(data: CheckoutRequest, response: Response):
    global order_counter

    if not cart:
        return {"error": "Cart is empty"}

    placed_orders = []
    total = 0

    for c in cart:
        order = {
            "order_id": order_counter,
            "customer_name": data.customer_name,
            "item": c["name"],
            "quantity": c["quantity"],
            "total_price": c["price"] * c["quantity"]
        }
        orders.append(order)
        placed_orders.append(order)
        total += order["total_price"]
        order_counter += 1

    cart.clear()
    response.status_code = 201

    return {"orders": placed_orders, "grand_total": total}