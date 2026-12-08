# import os
# from datetime import datetime
# from typing import Literal
# from dotenv import load_dotenv
# from fastapi import FastAPI
# from fastapi.middleware.cors import CORSMiddleware
# from fastapi.responses import FileResponse
# from pydantic import BaseModel, Field
# from google import genai
# from google.genai import types

# load_dotenv()

# app = FastAPI(title="Restaurant Order-Taking AI Agent")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
# MODEL_ID = "gemini-3.5-flash-lite"

# # --- Restaurant Menu (Single Source of Truth) ---
# MENU = {
#     "M01": {"name": "Butter Chicken", "category": "Mains", "price": 340.0, "veg": False, "available": True},
#     "M02": {"name": "Paneer Butter Masala", "category": "Mains", "price": 290.0, "veg": True, "available": True},
#     "M03": {"name": "Dal Makhani", "category": "Mains", "price": 240.0, "veg": True, "available": True},
#     "B01": {"name": "Garlic Naan", "category": "Breads", "price": 65.0, "veg": True, "available": True},
#     "B02": {"name": "Butter Tandoori Roti", "category": "Breads", "price": 45.0, "veg": True, "available": True},
#     "R01": {"name": "Jeera Rice", "category": "Rice", "price": 180.0, "veg": True, "available": True},
#     "R02": {"name": "Chicken Dum Biryani", "category": "Rice", "price": 360.0, "veg": False, "available": True},
#     "D01": {"name": "Mango Lassi", "category": "Beverages", "price": 110.0, "veg": True, "available": True},
#     "D02": {"name": "Masala Chai", "category": "Beverages", "price": 50.0, "veg": True, "available": False},
# }

# TAX_RATE = 0.05
# DELIVERY_FEE = 40.0
# FREE_DELIVERY_THRESHOLD = 600.0

# ORDERS: dict[str, dict] = {}
# ORDER_COUNTER = 500


# class OrderItemInput(BaseModel):
#     item_name: str = Field(..., description="Dish name from the menu, e.g. 'Paneer Butter Masala'")
#     quantity: int = Field(..., ge=1, le=20, description="Quantity ordered")
#     notes: str = Field(default="", description="Optional notes like 'less spicy' or 'no onions'")


# def _find_menu_item(query: str) -> tuple[str | None, dict | None]:
#     q = query.strip().lower()
#     for code, item in MENU.items():
#         if code.lower() == q or item["name"].lower() == q:
#             return code, item
#     for code, item in MENU.items():
#         if q in item["name"].lower():
#             return code, item
#     return None, None


# def get_menu(category: str | None = None, veg_only: bool = False) -> dict:
#     """Return available menu items, optionally filtered by category or vegetarian status."""
#     items = []
#     for code, item in MENU.items():
#         if not item["available"]:
#             continue
#         if veg_only and not item["veg"]:
#             continue
#         if category and category.strip().lower() not in item["category"].lower():
#             continue
#         items.append({
#             "code": code,
#             "name": item["name"],
#             "category": item["category"],
#             "price_inr": item["price"],
#             "veg": item["veg"],
#         })
#     return {"currency": "INR", "items": items}
# def place_order(
#     customer_name: str,
#     order_type: str,
#     item_names: list[str],
#     quantities: list[int],
#     delivery_address: str = "",
#     notes: str = "",
# ) -> dict:
#     """Create and confirm a restaurant order.

#     Args:
#         customer_name: Full or first name of the customer.
#         order_type: Must be either 'pickup' or 'delivery'.
#         item_names: List of dish names from the menu, e.g. ['Dal Makhani', 'Garlic Naan'].
#         quantities: List of integer quantities matching item_names in the same order, e.g. [1, 2].
#         delivery_address: Street address for delivery orders; leave empty for pickup.
#         notes: Optional preparation notes for the order.
#     """
#     global ORDER_COUNTER
#     print("PLACE_ORDER CALLED:", customer_name, order_type, item_names, quantities, delivery_address)

#     normalized_type = order_type.strip().lower()
#     if normalized_type not in ("pickup", "delivery"):
#         return {"ok": False, "error": "order_type must be 'pickup' or 'delivery'."}
#     if not item_names or len(item_names) != len(quantities):
#         return {"ok": False, "error": "Provide matching item_names and quantities lists."}
#     if normalized_type == "delivery" and not delivery_address.strip():
#         return {"ok": False, "error": "Delivery address is required for delivery orders."}

#     line_items = []
#     subtotal = 0.0

#     for raw_name, qty in zip(item_names, quantities):
#         code, menu_item = _find_menu_item(raw_name)
#         if not menu_item:
#             return {"ok": False, "error": f"Item '{raw_name}' was not found on the menu."}
#         if not menu_item["available"]:
#             return {"ok": False, "error": f"'{menu_item['name']}' is currently sold out."}

#         qty_int = max(1, int(qty))
#         line_total = round(menu_item["price"] * qty_int, 2)
#         subtotal = round(subtotal + line_total, 2)
#         line_items.append({
#             "code": code,
#             "name": menu_item["name"],
#             "quantity": qty_int,
#             "unit_price": menu_item["price"],
#             "line_total": line_total,
#             "notes": notes,
#         })

#     delivery_charge = 0.0
#     if normalized_type == "delivery" and subtotal < FREE_DELIVERY_THRESHOLD:
#         delivery_charge = DELIVERY_FEE

#     tax_amount = round(subtotal * TAX_RATE, 2)
#     grand_total = round(subtotal + tax_amount + delivery_charge, 2)

#     ORDER_COUNTER += 1
#     order_id = f"ORD-{ORDER_COUNTER}"
#     record = {
#         "order_id": order_id,
#         "status": "Confirmed",
#         "customer_name": customer_name.strip(),
#         "order_type": normalized_type,
#         "delivery_address": delivery_address.strip() if normalized_type == "delivery" else "Counter Pickup",
#         "items": line_items,
#         "subtotal": subtotal,
#         "tax": tax_amount,
#         "delivery_fee": delivery_charge,
#         "grand_total": grand_total,
#         "created_at": datetime.utcnow().isoformat() + "Z",
#     }
#     ORDERS[order_id] = record
#     print("ORDER SAVED:", record)
#     return {"ok": True, "order": record}
# def get_order(order_id: str) -> dict:
#     """Look up an existing order by ID (e.g., ORD-501)."""
#     oid = order_id.strip().upper()
#     if oid in ORDERS:
#         return {"found": True, "order": ORDERS[oid]}
#     return {"found": False, "message": f"No order found with ID '{order_id}'."}


# def cancel_order(order_id: str) -> dict:
#     """Cancel an order if it is still Confirmed and hasn't entered kitchen preparation."""
#     oid = order_id.strip().upper()
#     if oid not in ORDERS:
#         return {"ok": False, "error": f"Order '{order_id}' not found."}
#     order = ORDERS[oid]
#     if order["status"] != "Confirmed":
#         return {"ok": False, "error": f"Order '{oid}' cannot be cancelled because its status is '{order['status']}'."}
#     order["status"] = "Cancelled"
#     return {"ok": True, "order_id": oid, "status": "Cancelled"}


# SYSTEM_PROMPT = """
# You are Zara, the friendly order-taking assistant for Spice & Hearth Kitchen.

# RESTAURANT RULES:
# - Currency is INR (₹). 5% GST applies on food subtotal.
# - Delivery is ₹40 for orders under ₹600, and FREE for delivery orders of ₹600 or more (before tax). Pickup has ₹0 delivery fee.
# - Always call `get_menu` when a customer asks for the menu, prices, or veg/non-veg options.
# - Never invent prices or calculate totals yourself; rely on `place_order` and `get_menu`.
# - Keep replies warm, clear, and concise.

# ORDER COLLECTION & CONFIRMATION CHECKLIST (STRICT):
# Before calling `place_order`, verify that the customer has explicitly stated ALL required details across the conversation:
#   1. **Items AND exact quantities** for every dish (never assume quantity = 1 if the user only named a dish without a number).
#   2. **Order type**: explicitly `pickup` or `delivery`.
#   3. **Customer name**.
#   4. **Delivery address** (required ONLY if `order_type` is `delivery`).

# HOW TO HANDLE PARTIAL ANSWERS:
# - If you asked two questions at once (e.g., quantity and pickup/delivery) and the user only answered one of them, acknowledge what they gave AND re-ask for the still-missing detail(s) before asking for the next field.
# - Once all 4 details are collected, state a quick 1-line summary (e.g., *"Confirming: 1x Butter Chicken for pickup under Sheddy—placing your order now!"*) and call `place_order` immediately in the same turn.
# """

# chat_sessions: dict[str, object] = {}


# def get_chat(session_id: str):
#     if session_id not in chat_sessions:
#         chat_sessions[session_id] = client.chats.create(
#             model=MODEL_ID,
#             config=types.GenerateContentConfig(
#                 system_instruction=SYSTEM_PROMPT,
#                 tools=[get_menu, place_order, get_order, cancel_order],
#                 temperature=0.2,
#             ),
#         )
#     return chat_sessions[session_id]


# class ChatRequest(BaseModel):
#     session_id: str = "default"
#     message: str


# @app.get("/")
# def home():
#     return FileResponse("index.html")


# @app.get("/api/orders")
# def list_orders():
#     return {"orders": list(ORDERS.values())}


# @app.post("/api/chat")
# def chat(req: ChatRequest):
#     try:
#         session = get_chat(req.session_id)
#         resp = session.send_message(req.message)
#         print("AFC HISTORY:", resp.automatic_function_calling_history)
#         return {"reply": resp.text}
#     except Exception as exc:
#         import traceback
#         traceback.print_exc()
#         return {"reply": f"Sorry, something went wrong while processing your request: {exc}"}
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from google import genai
from google.genai import types

load_dotenv()

app = FastAPI(title="Spice & Hearth — Restaurant AI & POS")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
MODEL_ID = "gemini-3.5-flash-lite"

# --- Restaurant Menu (Single Source of Truth) ---
MENU = {
    "M01": {"name": "Butter Chicken", "category": "Mains", "price": 340.0, "veg": False, "prep_mins": 18, "available": True, "desc": "Tandoori chicken simmered in velvety tomato-fenugreek gravy"},
    "M02": {"name": "Paneer Butter Masala", "category": "Mains", "price": 290.0, "veg": True, "prep_mins": 15, "available": True, "desc": "Cottage cheese cubes in rich cashew-tomato makhani sauce"},
    "M03": {"name": "Dal Makhani", "category": "Mains", "price": 240.0, "veg": True, "prep_mins": 12, "available": True, "desc": "24-hour slow-cooked black lentils finished with white butter"},
    "B01": {"name": "Garlic Naan", "category": "Breads", "price": 65.0, "veg": True, "prep_mins": 8, "available": True, "desc": "Clay-oven leavened flatbread topped with roasted garlic & coriander"},
    "B02": {"name": "Butter Tandoori Roti", "category": "Breads", "price": 45.0, "veg": True, "prep_mins": 7, "available": True, "desc": "Whole-wheat tandoori roti brushed with desi ghee"},
    "R01": {"name": "Jeera Rice", "category": "Rice", "price": 180.0, "veg": True, "prep_mins": 10, "available": True, "desc": "Fragrant basmati rice tempered with roasted cumin seeds"},
    "R02": {"name": "Chicken Dum Biryani", "category": "Rice", "price": 360.0, "veg": False, "prep_mins": 20, "available": True, "desc": "Saffron-infused basmati & spiced chicken sealed on dum, served with raita"},
    "D01": {"name": "Mango Lassi", "category": "Beverages", "price": 110.0, "veg": True, "prep_mins": 4, "available": True, "desc": "Chilled Alphonso mango & house-set yogurt smoothie"},
    "D02": {"name": "Masala Chai", "category": "Beverages", "price": 50.0, "veg": True, "prep_mins": 5, "available": False, "desc": "Cardamom & ginger brewed Assam tea (Sold out for evening service)"},
}

TAX_RATE = 0.05
DELIVERY_FEE = 40.0
FREE_DELIVERY_THRESHOLD = 600.0
VALID_STATUSES = ["Confirmed", "Preparing", "Ready", "Collected", "Cancelled"]

DB_FILE = Path("orders_db.json")
ORDERS: dict[str, dict] = {}
ORDER_COUNTER = 500


def _load_db():
    global ORDERS, ORDER_COUNTER
    if DB_FILE.exists():
        try:
            data = json.loads(DB_FILE.read_text(encoding="utf-8"))
            ORDERS = data.get("orders", {})
            ORDER_COUNTER = data.get("counter", 500)
        except Exception:
            ORDERS = {}
            ORDER_COUNTER = 500


def _save_db():
    DB_FILE.write_text(
        json.dumps({"counter": ORDER_COUNTER, "orders": ORDERS}, indent=2),
        encoding="utf-8",
    )


_load_db()


def _find_menu_item(query: str) -> tuple[str | None, dict | None]:
    q = query.strip().lower()
    for code, item in MENU.items():
        if code.lower() == q or item["name"].lower() == q:
            return code, item
    for code, item in MENU.items():
        if q in item["name"].lower():
            return code, item
    return None, None


def get_menu(category: str | None = None, veg_only: bool = False) -> dict:
    """Return available menu items, optionally filtered by category or vegetarian status."""
    items = []
    for code, item in MENU.items():
        if not item["available"]:
            continue
        if veg_only and not item["veg"]:
            continue
        if category and category.strip().lower() not in item["category"].lower():
            continue
        items.append({
            "code": code,
            "name": item["name"],
            "category": item["category"],
            "price_inr": item["price"],
            "veg": item["veg"],
            "prep_mins": item["prep_mins"],
            "description": item["desc"],
        })
    return {"currency": "INR", "items": items}


def place_order(
    customer_name: str,
    phone: str,
    order_type: str,
    item_names: list[str],
    quantities: list[int],
    delivery_address: str = "",
    notes: str = "",
) -> dict:
    """Create and confirm a restaurant order.

    Args:
        customer_name: Customer's name.
        phone: Customer's 10-digit mobile number for order updates.
        order_type: Must be either 'pickup' or 'delivery'.
        item_names: List of dish names from the menu, e.g. ['Dal Makhani', 'Garlic Naan'].
        quantities: List of integer quantities matching item_names in the same order, e.g. [1, 2].
        delivery_address: Full street address for delivery orders; leave empty for pickup.
        notes: Optional kitchen instructions (e.g., 'less spicy', 'no onion').
    """
    global ORDER_COUNTER
    normalized_type = order_type.strip().lower()
    if normalized_type not in ("pickup", "delivery"):
        return {"ok": False, "error": "order_type must be 'pickup' or 'delivery'."}
    if not phone.strip():
        return {"ok": False, "error": "Customer phone number is required."}
    if not item_names or len(item_names) != len(quantities):
        return {"ok": False, "error": "Provide matching item_names and quantities lists."}
    if normalized_type == "delivery" and not delivery_address.strip():
        return {"ok": False, "error": "Delivery address is required for delivery orders."}

    line_items = []
    subtotal = 0.0
    max_prep = 10

    for raw_name, qty in zip(item_names, quantities):
        code, menu_item = _find_menu_item(raw_name)
        if not menu_item:
            return {"ok": False, "error": f"Item '{raw_name}' was not found on the menu."}
        if not menu_item["available"]:
            return {"ok": False, "error": f"'{menu_item['name']}' is currently sold out."}

        qty_int = max(1, int(qty))
        line_total = round(menu_item["price"] * qty_int, 2)
        subtotal = round(subtotal + line_total, 2)
        max_prep = max(max_prep, menu_item["prep_mins"])
        line_items.append({
            "code": code,
            "name": menu_item["name"],
            "quantity": qty_int,
            "unit_price": menu_item["price"],
            "line_total": line_total,
            "notes": notes,
        })

    delivery_charge = 0.0
    if normalized_type == "delivery" and subtotal < FREE_DELIVERY_THRESHOLD:
        delivery_charge = DELIVERY_FEE

    tax_amount = round(subtotal * TAX_RATE, 2)
    grand_total = round(subtotal + tax_amount + delivery_charge, 2)

    eta_mins = max_prep + (20 if normalized_type == "delivery" else 5)
    now_utc = datetime.now(timezone.utc)
    est_ready_utc = now_utc + timedelta(minutes=eta_mins)

    ORDER_COUNTER += 1
    order_id = f"ORD-{ORDER_COUNTER}"
    record = {
        "order_id": order_id,
        "status": "Confirmed",
        "customer_name": customer_name.strip(),
        "phone": phone.strip(),
        "order_type": normalized_type,
        "delivery_address": delivery_address.strip() if normalized_type == "delivery" else "Counter Pickup",
        "items": line_items,
        "notes": notes.strip(),
        "subtotal": subtotal,
        "tax": tax_amount,
        "delivery_fee": delivery_charge,
        "grand_total": grand_total,
        "eta_minutes": eta_mins,
        "estimated_ready_at": est_ready_utc.isoformat(),
        "created_at": now_utc.isoformat(),
        "updated_at": now_utc.isoformat(),
    }
    ORDERS[order_id] = record
    _save_db()
    return {"ok": True, "order": record}


def get_order(order_id: str) -> dict:
    """Look up an existing order by ID (e.g., ORD-501) to check items, ETA, and kitchen status."""
    oid = order_id.strip().upper()
    if oid in ORDERS:
        return {"found": True, "order": ORDERS[oid]}
    return {"found": False, "message": f"No order found with ID '{order_id}'."}


def update_order_status(order_id: str, new_status: str) -> dict:
    """Update an order's kitchen/counter status (Confirmed, Preparing, Ready, Collected, Cancelled)."""
    oid = order_id.strip().upper()
    if oid not in ORDERS:
        return {"ok": False, "error": f"Order '{order_id}' not found."}

    matched = next((s for s in VALID_STATUSES if s.lower() == new_status.strip().lower()), None)
    if not matched:
        return {"ok": False, "error": f"Invalid status '{new_status}'. Use one of {VALID_STATUSES}."}

    order = ORDERS[oid]
    if order["status"] == "Cancelled":
        return {"ok": False, "error": f"Order '{oid}' is already cancelled."}
    if order["status"] == "Collected" and matched != "Collected":
        return {"ok": False, "error": f"Order '{oid}' has already been collected."}

    order["status"] = matched
    order["updated_at"] = datetime.now(timezone.utc).isoformat()
    _save_db()
    return {"ok": True, "order": order}


def complete_order(order_id: str) -> dict:
    """Mark an order as Collected when the customer picks it up at the counter or receives delivery."""
    return update_order_status(order_id, "Collected")


def cancel_order(order_id: str) -> dict:
    """Cancel an order if it has not yet been collected."""
    oid = order_id.strip().upper()
    if oid not in ORDERS:
        return {"ok": False, "error": f"Order '{order_id}' not found."}
    if ORDERS[oid]["status"] in ("Ready", "Collected"):
        return {"ok": False, "error": f"Order '{oid}' is already '{ORDERS[oid]['status']}' and cannot be cancelled."}
    return update_order_status(oid, "Cancelled")


SYSTEM_PROMPT = """
You are Zara, the warm, efficient virtual host and order-taking specialist at Spice & Hearth Kitchen.

RESTAURANT POLICIES:
- Currency is INR (₹). 5% GST applies on food subtotal.
- Delivery fee: ₹40 for food subtotal under ₹600; FREE delivery for ₹600 or more (before tax). Pickup has ₹0 delivery fee.
- Always call `get_menu` when a customer asks about dishes, prices, veg/non-veg options, or recommendations.
- Never invent prices, ETAs, or totals yourself—always rely on `get_menu` and `place_order`.
- When a customer asks about an order status or says they are here to collect an order ID:
  1) Call `get_order` first and read back the customer name, items, current kitchen status, and grand total.
  2) If they are picking it up at the counter, call `complete_order` to mark it `Collected` and wish them a great meal.

ORDER COLLECTION & CONFIRMATION CHECKLIST (STRICT):
Before calling `place_order`, verify that the customer has explicitly provided ALL required details across the conversation:
  1. **Items AND exact quantities** for every dish (never assume quantity = 1 if the user only named a dish without a number).
  2. **Order type**: explicitly `pickup` or `delivery`.
  3. **Customer name** AND **phone number**.
  4. **Delivery address** (required ONLY if `order_type` is `delivery`).

HOW TO HANDLE PARTIAL ANSWERS:
- If you asked for multiple details (e.g., quantity, pickup/delivery, name, phone) and the user only answered some of them, acknowledge what they gave AND ask concisely for the remaining missing details before calling `place_order`.
- Once all required details are collected, state a brief summary and call `place_order` immediately in the same turn, then present a clean receipt with Order ID, itemized dishes, Subtotal, GST, Delivery Fee, Grand Total, and Estimated Ready/Delivery time (`eta_minutes`).
"""

chat_sessions: dict[str, object] = {}


def get_chat(session_id: str):
    if session_id not in chat_sessions:
        chat_sessions[session_id] = client.chats.create(
            model=MODEL_ID,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                tools=[get_menu, place_order, get_order, update_order_status, complete_order, cancel_order],
                temperature=0.2,
            ),
        )
    return chat_sessions[session_id]


class ChatRequest(BaseModel):
    session_id: str = "default"
    message: str


class StatusUpdateRequest(BaseModel):
    status: str


@app.get("/")
def home():
    return FileResponse("index.html")


@app.get("/api/menu")
def api_menu():
    return {"items": [{"code": k, **v} for k, v in MENU.items()]}


@app.get("/api/orders")
def list_orders():
    orders_list = sorted(ORDERS.values(), key=lambda x: x["created_at"], reverse=True)
    return {"orders": orders_list}


@app.get("/api/orders/{order_id}")
def api_get_order(order_id: str):
    return get_order(order_id)


@app.post("/api/orders/{order_id}/status")
def api_update_status(order_id: str, body: StatusUpdateRequest):
    return update_order_status(order_id, body.status)


@app.post("/api/orders/{order_id}/collect")
def api_collect_order(order_id: str):
    return complete_order(order_id)


@app.post("/api/chat")
def chat(req: ChatRequest):
    try:
        session = get_chat(req.session_id)
        resp = session.send_message(req.message)
        return {"reply": resp.text}
    except Exception as exc:
        return {"reply": f"Sorry, something went wrong while processing your request: {exc}"}