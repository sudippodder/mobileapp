from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timedelta
from passlib.context import CryptContext
import jwt
from woocommerce import API
import base64

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
SECRET_KEY = os.environ.get("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# Security
security = HTTPBearer()

# WooCommerce API setup
WOOCOMMERCE_URL = os.environ.get("WOOCOMMERCE_URL", "http://localhost/woocommerce")
WOOCOMMERCE_CONSUMER_KEY = os.environ.get("WOOCOMMERCE_CONSUMER_KEY", "")
WOOCOMMERCE_CONSUMER_SECRET = os.environ.get("WOOCOMMERCE_CONSUMER_SECRET", "")

wcapi = None
if WOOCOMMERCE_CONSUMER_KEY and WOOCOMMERCE_CONSUMER_SECRET:
    wcapi = API(
        url=WOOCOMMERCE_URL,
        consumer_key=WOOCOMMERCE_CONSUMER_KEY,
        consumer_secret=WOOCOMMERCE_CONSUMER_SECRET,
        version="wc/v3",
        timeout=10
    )

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# ========== MODELS ==========

class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    username: str
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class UserRegister(BaseModel):
    email: EmailStr
    username: str
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user: Dict[str, Any]

class Product(BaseModel):
    id: str
    name: str
    description: str
    price: float
    regular_price: float
    sale_price: Optional[float] = None
    image: str  # base64 encoded
    images: List[str] = []  # Additional images in base64
    category: str
    category_id: str
    stock_status: str = "instock"
    rating: float = 4.5
    rating_count: int = 0

class Category(BaseModel):
    id: str
    name: str
    slug: str
    count: int = 0
    image: str = ""

class CartItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    product_id: str
    product_name: str
    product_price: float
    product_image: str
    quantity: int = 1
    created_at: datetime = Field(default_factory=datetime.utcnow)

class CartItemAdd(BaseModel):
    product_id: str
    quantity: int = 1

class CartItemUpdate(BaseModel):
    quantity: int

class Order(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    order_number: str
    items: List[Dict[str, Any]]
    total: float
    status: str = "pending"
    payment_method: str = "paypal"
    shipping_address: Optional[Dict[str, Any]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class OrderCreate(BaseModel):
    items: List[Dict[str, Any]]
    total: float
    payment_method: str = "paypal"
    shipping_address: Optional[Dict[str, Any]] = None


# ========== HELPER FUNCTIONS ==========

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    
    user = await db.users.find_one({"id": user_id})
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return User(**user)


# ========== SEED DATA ==========

async def seed_database():
    """Seed database with sample electronics products"""
    
    # Check if already seeded
    product_count = await db.products.count_documents({})
    if product_count > 0:
        logger.info("Database already seeded")
        return
    
    logger.info("Seeding database with sample products...")
    
    # Categories
    categories = [
        {"id": "cat-1", "name": "Smartphones", "slug": "smartphones", "count": 5},
        {"id": "cat-2", "name": "Laptops", "slug": "laptops", "count": 5},
        {"id": "cat-3", "name": "Headphones", "slug": "headphones", "count": 5},
        {"id": "cat-4", "name": "Smartwatches", "slug": "smartwatches", "count": 5},
    ]
    
    await db.categories.insert_many(categories)
    
    # Sample products (20 electronics items)
    products = [
        # Smartphones
        {"id": "prod-1", "name": "iPhone 15 Pro", "description": "Latest Apple smartphone with A17 Pro chip, titanium design, and advanced camera system.", "price": 999.99, "regular_price": 999.99, "sale_price": None, "image": "", "images": [], "category": "Smartphones", "category_id": "cat-1", "stock_status": "instock", "rating": 4.8, "rating_count": 245},
        {"id": "prod-2", "name": "Samsung Galaxy S24 Ultra", "description": "Flagship Android phone with S Pen, 200MP camera, and AI features.", "price": 1199.99, "regular_price": 1199.99, "sale_price": None, "image": "", "images": [], "category": "Smartphones", "category_id": "cat-1", "stock_status": "instock", "rating": 4.7, "rating_count": 189},
        {"id": "prod-3", "name": "Google Pixel 8 Pro", "description": "Google's flagship with Tensor G3 chip and best-in-class AI photography.", "price": 899.99, "regular_price": 999.99, "sale_price": 899.99, "image": "", "images": [], "category": "Smartphones", "category_id": "cat-1", "stock_status": "instock", "rating": 4.6, "rating_count": 156},
        {"id": "prod-4", "name": "OnePlus 12", "description": "Fast charging flagship with Snapdragon 8 Gen 3 and 120Hz display.", "price": 799.99, "regular_price": 799.99, "sale_price": None, "image": "", "images": [], "category": "Smartphones", "category_id": "cat-1", "stock_status": "instock", "rating": 4.5, "rating_count": 98},
        {"id": "prod-5", "name": "Xiaomi 14 Pro", "description": "Premium smartphone with Leica camera system and fast wireless charging.", "price": 699.99, "regular_price": 799.99, "sale_price": 699.99, "image": "", "images": [], "category": "Smartphones", "category_id": "cat-1", "stock_status": "instock", "rating": 4.4, "rating_count": 87},
        
        # Laptops
        {"id": "prod-6", "name": "MacBook Pro 16\"", "description": "Powerful laptop with M3 Max chip, 16-inch Liquid Retina XDR display.", "price": 2499.99, "regular_price": 2499.99, "sale_price": None, "image": "", "images": [], "category": "Laptops", "category_id": "cat-2", "stock_status": "instock", "rating": 4.9, "rating_count": 312},
        {"id": "prod-7", "name": "Dell XPS 15", "description": "Premium Windows laptop with Intel Core i9 and NVIDIA RTX 4070.", "price": 1899.99, "regular_price": 1899.99, "sale_price": None, "image": "", "images": [], "category": "Laptops", "category_id": "cat-2", "stock_status": "instock", "rating": 4.6, "rating_count": 198},
        {"id": "prod-8", "name": "ASUS ROG Zephyrus G14", "description": "Gaming laptop with AMD Ryzen 9 and RTX 4060 in a compact form.", "price": 1599.99, "regular_price": 1799.99, "sale_price": 1599.99, "image": "", "images": [], "category": "Laptops", "category_id": "cat-2", "stock_status": "instock", "rating": 4.7, "rating_count": 167},
        {"id": "prod-9", "name": "Lenovo ThinkPad X1 Carbon", "description": "Business ultrabook with Intel Core i7 and long battery life.", "price": 1399.99, "regular_price": 1399.99, "sale_price": None, "image": "", "images": [], "category": "Laptops", "category_id": "cat-2", "stock_status": "instock", "rating": 4.5, "rating_count": 142},
        {"id": "prod-10", "name": "HP Spectre x360", "description": "Convertible laptop with OLED touchscreen and Intel Evo platform.", "price": 1299.99, "regular_price": 1499.99, "sale_price": 1299.99, "image": "", "images": [], "category": "Laptops", "category_id": "cat-2", "stock_status": "instock", "rating": 4.4, "rating_count": 123},
        
        # Headphones
        {"id": "prod-11", "name": "Sony WH-1000XM5", "description": "Industry-leading noise cancelling headphones with premium sound.", "price": 399.99, "regular_price": 399.99, "sale_price": None, "image": "", "images": [], "category": "Headphones", "category_id": "cat-3", "stock_status": "instock", "rating": 4.8, "rating_count": 876},
        {"id": "prod-12", "name": "AirPods Pro (2nd Gen)", "description": "Apple's premium wireless earbuds with adaptive audio and USB-C.", "price": 249.99, "regular_price": 249.99, "sale_price": None, "image": "", "images": [], "category": "Headphones", "category_id": "cat-3", "stock_status": "instock", "rating": 4.7, "rating_count": 654},
        {"id": "prod-13", "name": "Bose QuietComfort Ultra", "description": "Premium noise cancelling headphones with spatial audio.", "price": 429.99, "regular_price": 429.99, "sale_price": None, "image": "", "images": [], "category": "Headphones", "category_id": "cat-3", "stock_status": "instock", "rating": 4.6, "rating_count": 432},
        {"id": "prod-14", "name": "Sennheiser Momentum 4", "description": "Audiophile wireless headphones with 60-hour battery life.", "price": 349.99, "regular_price": 399.99, "sale_price": 349.99, "image": "", "images": [], "category": "Headphones", "category_id": "cat-3", "stock_status": "instock", "rating": 4.7, "rating_count": 298},
        {"id": "prod-15", "name": "Beats Studio Pro", "description": "Premium headphones with lossless audio and personalized spatial audio.", "price": 349.99, "regular_price": 349.99, "sale_price": None, "image": "", "images": [], "category": "Headphones", "category_id": "cat-3", "stock_status": "instock", "rating": 4.5, "rating_count": 234},
        
        # Smartwatches
        {"id": "prod-16", "name": "Apple Watch Series 9", "description": "Advanced health and fitness tracking with bright display and S9 chip.", "price": 399.99, "regular_price": 399.99, "sale_price": None, "image": "", "images": [], "category": "Smartwatches", "category_id": "cat-4", "stock_status": "instock", "rating": 4.8, "rating_count": 567},
        {"id": "prod-17", "name": "Samsung Galaxy Watch 6", "description": "Comprehensive health monitoring with Wear OS and Samsung ecosystem.", "price": 299.99, "regular_price": 299.99, "sale_price": None, "image": "", "images": [], "category": "Smartwatches", "category_id": "cat-4", "stock_status": "instock", "rating": 4.6, "rating_count": 389},
        {"id": "prod-18", "name": "Garmin Fenix 7", "description": "Premium multisport GPS watch with solar charging and rugged design.", "price": 699.99, "regular_price": 799.99, "sale_price": 699.99, "image": "", "images": [], "category": "Smartwatches", "category_id": "cat-4", "stock_status": "instock", "rating": 4.7, "rating_count": 298},
        {"id": "prod-19", "name": "Fitbit Sense 2", "description": "Health-focused smartwatch with stress management and sleep tracking.", "price": 249.99, "regular_price": 249.99, "sale_price": None, "image": "", "images": [], "category": "Smartwatches", "category_id": "cat-4", "stock_status": "instock", "rating": 4.4, "rating_count": 234},
        {"id": "prod-20", "name": "Amazfit GTR 4", "description": "Budget-friendly smartwatch with long battery life and GPS.", "price": 199.99, "regular_price": 249.99, "sale_price": 199.99, "image": "", "images": [], "category": "Smartwatches", "category_id": "cat-4", "stock_status": "instock", "rating": 4.3, "rating_count": 178},
    ]
    
    await db.products.insert_many(products)
    
    logger.info(f"Seeded {len(products)} products and {len(categories)} categories")


# ========== AUTH ROUTES ==========

@api_router.post("/auth/register", response_model=Token)
async def register(user_data: UserRegister):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user = User(
        email=user_data.email,
        username=user_data.username,
        hashed_password=hash_password(user_data.password)
    )
    
    await db.users.insert_one(user.dict())
    
    # Create token
    access_token = create_access_token(data={"sub": user.id})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "username": user.username
        }
    }

@api_router.post("/auth/login", response_model=Token)
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email})
    if not user or not verify_password(credentials.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    access_token = create_access_token(data={"sub": user["id"]})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "email": user["email"],
            "username": user["username"]
        }
    }

@api_router.get("/auth/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "username": current_user.username
    }


# ========== PRODUCT ROUTES ==========

@api_router.get("/products")
async def get_products(
    search: Optional[str] = None,
    category: Optional[str] = None,
    page: int = 1,
    per_page: int = 20
):
    """Get products with optional search and category filter"""
    query = {}
    
    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}}
        ]
    
    if category:
        query["category_id"] = category
    
    skip = (page - 1) * per_page
    products = await db.products.find(query).skip(skip).limit(per_page).to_list(per_page)
    total = await db.products.count_documents(query)
    
    # Remove MongoDB _id field
    for product in products:
        if '_id' in product:
            del product['_id']
    
    return {
        "products": products,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page
    }

@api_router.get("/products/{product_id}")
async def get_product(product_id: str):
    """Get product by ID"""
    product = await db.products.find_one({"id": product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if '_id' in product:
        del product['_id']
    return product

@api_router.get("/categories")
async def get_categories():
    """Get all categories"""
    categories = await db.categories.find().to_list(100)
    for category in categories:
        if '_id' in category:
            del category['_id']
    return categories


# ========== CART ROUTES ==========

@api_router.post("/cart/add")
async def add_to_cart(
    item: CartItemAdd,
    current_user: User = Depends(get_current_user)
):
    """Add item to cart"""
    # Get product details
    product = await db.products.find_one({"id": item.product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Check if item already in cart
    existing_item = await db.cart.find_one({
        "user_id": current_user.id,
        "product_id": item.product_id
    })
    
    if existing_item:
        # Update quantity
        new_quantity = existing_item["quantity"] + item.quantity
        await db.cart.update_one(
            {"id": existing_item["id"]},
            {"$set": {"quantity": new_quantity}}
        )
        return {"message": "Cart updated", "quantity": new_quantity}
    else:
        # Create new cart item
        cart_item = CartItem(
            user_id=current_user.id,
            product_id=product["id"],
            product_name=product["name"],
            product_price=product["price"],
            product_image=product["image"],
            quantity=item.quantity
        )
        await db.cart.insert_one(cart_item.dict())
        return {"message": "Item added to cart", "item": cart_item.dict()}

@api_router.get("/cart")
async def get_cart(current_user: User = Depends(get_current_user)):
    """Get user's cart"""
    cart_items = await db.cart.find({"user_id": current_user.id}).to_list(100)
    for item in cart_items:
        if '_id' in item:
            del item['_id']
    total = sum(item["product_price"] * item["quantity"] for item in cart_items)
    
    return {
        "items": cart_items,
        "total": total,
        "count": len(cart_items)
    }

@api_router.put("/cart/update/{item_id}")
async def update_cart_item(
    item_id: str,
    update: CartItemUpdate,
    current_user: User = Depends(get_current_user)
):
    """Update cart item quantity"""
    result = await db.cart.update_one(
        {"id": item_id, "user_id": current_user.id},
        {"$set": {"quantity": update.quantity}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Cart item not found")
    
    return {"message": "Cart item updated"}

@api_router.delete("/cart/remove/{item_id}")
async def remove_from_cart(
    item_id: str,
    current_user: User = Depends(get_current_user)
):
    """Remove item from cart"""
    result = await db.cart.delete_one({"id": item_id, "user_id": current_user.id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Cart item not found")
    
    return {"message": "Item removed from cart"}

@api_router.delete("/cart/clear")
async def clear_cart(current_user: User = Depends(get_current_user)):
    """Clear all items from cart"""
    await db.cart.delete_many({"user_id": current_user.id})
    return {"message": "Cart cleared"}


# ========== ORDER ROUTES ==========

@api_router.post("/orders")
async def create_order(
    order_data: OrderCreate,
    current_user: User = Depends(get_current_user)
):
    """Create a new order"""
    # Generate order number
    order_count = await db.orders.count_documents({})
    order_number = f"ORD-{order_count + 1:06d}"
    
    order = Order(
        user_id=current_user.id,
        order_number=order_number,
        items=order_data.items,
        total=order_data.total,
        payment_method=order_data.payment_method,
        shipping_address=order_data.shipping_address,
        status="processing"
    )
    
    await db.orders.insert_one(order.dict())
    
    # Clear cart after order
    await db.cart.delete_many({"user_id": current_user.id})
    
    return order.dict()

@api_router.get("/orders")
async def get_orders(current_user: User = Depends(get_current_user)):
    """Get user's orders"""
    orders = await db.orders.find({"user_id": current_user.id}).sort("created_at", -1).to_list(100)
    for order in orders:
        if '_id' in order:
            del order['_id']
    return orders

@api_router.get("/orders/{order_id}")
async def get_order(
    order_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get order by ID"""
    order = await db.orders.find_one({"id": order_id, "user_id": current_user.id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if '_id' in order:
        del order['_id']
    return order


# ========== ROOT ROUTE ==========

@api_router.get("/")
async def root():
    return {
        "message": "Ecommerce API with WooCommerce Support",
        "version": "1.0.0",
        "endpoints": {
            "auth": "/api/auth/register, /api/auth/login, /api/auth/me",
            "products": "/api/products, /api/products/{id}, /api/categories",
            "cart": "/api/cart, /api/cart/add, /api/cart/update/{id}, /api/cart/remove/{id}",
            "orders": "/api/orders, /api/orders/{id}"
        }
    }


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@app.on_event("startup")
async def startup_event():
    """Seed database on startup"""
    await seed_database()

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
