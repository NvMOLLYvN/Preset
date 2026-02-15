from fastapi import FastAPI, APIRouter, Depends, HTTPException, status
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
import os
import logging
from pathlib import Path
from typing import List
from decimal import Decimal
from contextlib import asynccontextmanager

# Import models and schemas
from models.database import get_db, init_db, engine
from models.models import Category, Product, Order, OrderItem, OrderStatus
from schemas.schemas import (
    CategoryWithProducts, ProductResponse, ProductCreate,
    OrderCreate, OrderResponse, OrderStatusResponse,
    MenuResponse, CategoryCreate
)

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Lifespan context manager
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting up - initializing database...")
    await init_db()
    await seed_sample_data()
    yield
    # Shutdown
    logger.info("Shutting down...")


# Create the main app
app = FastAPI(
    title="Restaurant Management API",
    description="API for Restaurant Menu and Order Management",
    version="1.0.0",
    lifespan=lifespan
)

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# ============ Seed Sample Data ============
async def seed_sample_data():
    """Seed database with sample menu data"""
    from models.database import async_session
    
    async with async_session() as session:
        # Check if data already exists
        result = await session.execute(select(Category))
        if result.scalars().first():
            logger.info("Database already seeded")
            return
        
        logger.info("Seeding sample data...")
        
        # Create categories
        categories_data = [
            {"name": "Appetizers", "slug": "appetizers"},
            {"name": "Main Courses", "slug": "main-courses"},
            {"name": "Pizzas", "slug": "pizzas"},
            {"name": "Burgers", "slug": "burgers"},
            {"name": "Desserts", "slug": "desserts"},
            {"name": "Beverages", "slug": "beverages"},
        ]
        
        categories = []
        for cat_data in categories_data:
            cat = Category(**cat_data)
            session.add(cat)
            categories.append(cat)
        
        await session.flush()
        
        # Create products
        products_data = [
            # Appetizers
            {"category_id": categories[0].id, "name": "Crispy Calamari", "description": "Golden fried squid rings served with zesty marinara sauce", "price": Decimal("12.99"), "image_url": "https://images.unsplash.com/photo-1603133872878-684f208fb84b?w=400", "calories": 380},
            {"category_id": categories[0].id, "name": "Bruschetta", "description": "Toasted bread topped with fresh tomatoes, basil, and garlic", "price": Decimal("8.99"), "image_url": "https://images.unsplash.com/photo-1572695157366-5e585ab2b69f?w=400", "calories": 220},
            {"category_id": categories[0].id, "name": "Chicken Wings", "description": "Crispy wings tossed in your choice of buffalo or BBQ sauce", "price": Decimal("14.99"), "image_url": "https://images.unsplash.com/photo-1527477396000-e27163b481c2?w=400", "calories": 450},
            
            # Main Courses
            {"category_id": categories[1].id, "name": "Grilled Salmon", "description": "Atlantic salmon with lemon butter, served with seasonal vegetables", "price": Decimal("26.99"), "image_url": "https://images.unsplash.com/photo-1467003909585-2f8a72700288?w=400", "calories": 520},
            {"category_id": categories[1].id, "name": "Ribeye Steak", "description": "12oz prime ribeye, cooked to perfection with garlic herb butter", "price": Decimal("34.99"), "image_url": "https://images.unsplash.com/photo-1600891964092-4316c288032e?w=400", "calories": 680},
            {"category_id": categories[1].id, "name": "Pasta Carbonara", "description": "Creamy pasta with pancetta, parmesan, and black pepper", "price": Decimal("18.99"), "image_url": "https://images.unsplash.com/photo-1612874742237-6526221588e3?w=400", "calories": 720},
            
            # Pizzas
            {"category_id": categories[2].id, "name": "Margherita Pizza", "description": "Classic tomato sauce, fresh mozzarella, and basil", "price": Decimal("16.99"), "image_url": "https://images.unsplash.com/photo-1604382355076-af4b0eb60143?w=400", "calories": 850},
            {"category_id": categories[2].id, "name": "Pepperoni Pizza", "description": "Loaded with pepperoni and melted mozzarella cheese", "price": Decimal("18.99"), "image_url": "https://images.unsplash.com/photo-1628840042765-356cda07504e?w=400", "calories": 920},
            {"category_id": categories[2].id, "name": "BBQ Chicken Pizza", "description": "Grilled chicken, red onions, and tangy BBQ sauce", "price": Decimal("19.99"), "image_url": "https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?w=400", "calories": 880},
            
            # Burgers
            {"category_id": categories[3].id, "name": "Classic Cheeseburger", "description": "Angus beef patty with cheddar, lettuce, tomato, and special sauce", "price": Decimal("15.99"), "image_url": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=400", "calories": 750},
            {"category_id": categories[3].id, "name": "Bacon Deluxe Burger", "description": "Double patty with crispy bacon, cheese, and caramelized onions", "price": Decimal("18.99"), "image_url": "https://images.unsplash.com/photo-1553979459-d2229ba7433b?w=400", "calories": 980},
            {"category_id": categories[3].id, "name": "Veggie Burger", "description": "Plant-based patty with avocado, sprouts, and chipotle mayo", "price": Decimal("14.99"), "image_url": "https://images.unsplash.com/photo-1520072959219-c595dc870360?w=400", "calories": 520},
            
            # Desserts
            {"category_id": categories[4].id, "name": "Chocolate Lava Cake", "description": "Warm chocolate cake with molten center, served with vanilla ice cream", "price": Decimal("9.99"), "image_url": "https://images.unsplash.com/photo-1624353365286-3f8d62daad51?w=400", "calories": 480},
            {"category_id": categories[4].id, "name": "Tiramisu", "description": "Classic Italian dessert with espresso-soaked ladyfingers", "price": Decimal("8.99"), "image_url": "https://images.unsplash.com/photo-1571877227200-a0d98ea607e9?w=400", "calories": 350},
            {"category_id": categories[4].id, "name": "New York Cheesecake", "description": "Creamy cheesecake with graham cracker crust and berry compote", "price": Decimal("8.99"), "image_url": "https://images.unsplash.com/photo-1533134242443-d4fd215305ad?w=400", "calories": 420},
            
            # Beverages
            {"category_id": categories[5].id, "name": "Fresh Lemonade", "description": "House-made lemonade with fresh mint", "price": Decimal("4.99"), "image_url": "https://images.unsplash.com/photo-1621263764928-df1444c5e859?w=400", "calories": 120},
            {"category_id": categories[5].id, "name": "Iced Coffee", "description": "Cold brew coffee served over ice", "price": Decimal("5.99"), "image_url": "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?w=400", "calories": 80},
            {"category_id": categories[5].id, "name": "Mango Smoothie", "description": "Blended mango with yogurt and honey", "price": Decimal("6.99"), "image_url": "https://images.unsplash.com/photo-1623065422902-30a2d299bbe4?w=400", "calories": 180},
        ]
        
        for prod_data in products_data:
            prod = Product(**prod_data)
            session.add(prod)
        
        await session.commit()
        logger.info("Sample data seeded successfully!")


# ============ API Endpoints ============

@api_router.get("/")
async def root():
    return {"message": "Welcome to Restaurant API", "version": "1.0.0"}


@api_router.get("/menu", response_model=MenuResponse)
async def get_menu(db: AsyncSession = Depends(get_db)):
    """Get all categories with their available products"""
    result = await db.execute(
        select(Category)
        .options(selectinload(Category.products))
        .order_by(Category.id)
    )
    categories = result.scalars().all()
    
    # Filter to only available products
    menu_categories = []
    for cat in categories:
        cat_dict = {
            "id": cat.id,
            "name": cat.name,
            "slug": cat.slug,
            "products": [
                {
                    "id": p.id,
                    "name": p.name,
                    "description": p.description,
                    "price": p.price,
                    "image_url": p.image_url,
                    "is_available": p.is_available,
                    "calories": p.calories,
                    "category_id": p.category_id
                }
                for p in cat.products if p.is_available
            ]
        }
        menu_categories.append(cat_dict)
    
    return {"categories": menu_categories}


@api_router.post("/orders", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(order_data: OrderCreate, db: AsyncSession = Depends(get_db)):
    """Create a new order with validation"""
    
    # Get all product IDs from the order
    product_ids = [item.product_id for item in order_data.items]
    
    # Fetch products from database
    result = await db.execute(
        select(Product).where(Product.id.in_(product_ids))
    )
    products = {p.id: p for p in result.scalars().all()}
    
    # Validate all products exist and are available
    total_price = Decimal("0.00")
    order_items_data = []
    
    for item in order_data.items:
        product = products.get(item.product_id)
        if not product:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product with ID {item.product_id} not found"
            )
        if not product.is_available:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product '{product.name}' is not available"
            )
        
        item_total = product.price * item.quantity
        total_price += item_total
        order_items_data.append({
            "product_id": item.product_id,
            "quantity": item.quantity,
            "price_at_time": product.price
        })
    
    # Create order
    order = Order(
        customer_name=order_data.customer_name,
        phone=order_data.phone,
        address=order_data.address,
        total_price=total_price,
        status=OrderStatus.PENDING
    )
    db.add(order)
    await db.flush()
    
    # Create order items
    for item_data in order_items_data:
        order_item = OrderItem(
            order_id=order.id,
            **item_data
        )
        db.add(order_item)
    
    await db.commit()
    await db.refresh(order)
    
    # Fetch order with items
    result = await db.execute(
        select(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.product))
        .where(Order.id == order.id)
    )
    order = result.scalar_one()
    
    return order


@api_router.get("/orders/{order_id}", response_model=OrderResponse)
async def get_order(order_id: int, db: AsyncSession = Depends(get_db)):
    """Get order status and details by ID"""
    result = await db.execute(
        select(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.product))
        .where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order with ID {order_id} not found"
        )
    
    return order


@api_router.patch("/orders/{order_id}/status")
async def update_order_status(
    order_id: int,
    new_status: OrderStatus,
    db: AsyncSession = Depends(get_db)
):
    """Update order status (for admin use)"""
    result = await db.execute(
        select(Order).where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order with ID {order_id} not found"
        )
    
    order.status = new_status
    await db.commit()
    
    return {"message": f"Order {order_id} status updated to {new_status.value}"}


# Include the router in the main app
app.include_router(api_router)

# Mount static files (for frontend)
app.mount("/static", StaticFiles(directory=str(ROOT_DIR / "static")), name="static")


# Serve index.html for root path
@app.get("/")
async def serve_frontend():
    return FileResponse(str(ROOT_DIR / "static" / "index.html"))


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
