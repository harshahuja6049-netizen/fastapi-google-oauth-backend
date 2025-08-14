from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List
from datetime import datetime, timedelta
from ..database import get_supabase_client
from ..models import Order, OrderCreate, CustomerOrderCount, DailyRevenue, RestaurantOrderSummary
from ..jwt_utils import verify_jwt_token

router = APIRouter(prefix="/orders", tags=["Orders"])

@router.post("/", response_model=Order)
async def create_order(order: OrderCreate, payload: dict = Depends(verify_jwt_token)):
    """Create a new order (only if payment status is 'pass')"""
    try:
        supabase = get_supabase_client()
        customer_id = payload["sub"]
        
        # Verify the customer_id matches the authenticated user
        if order.customer_id != customer_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only create orders for yourself"
            )
        
        # Verify payment status is 'pass'
        payment_result = supabase.table("payments").select("status").eq("transaction_id", order.transaction_id).execute()
        
        if not payment_result.data:
            raise HTTPException(status_code=404, detail="Payment not found")
        
        payment_status = payment_result.data[0]["status"]
        if payment_status != "pass":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Orders can only be placed after successful payment"
            )
        
        # Verify restaurant exists
        restaurant_result = supabase.table("restaurants").select("restaurant_id").eq("restaurant_id", order.restaurant_id).execute()
        if not restaurant_result.data:
            raise HTTPException(status_code=404, detail="Restaurant not found")
        
        # Create order
        result = supabase.table("orders").insert(order.dict()).execute()
        
        if not result.data:
            raise HTTPException(status_code=500, detail="Failed to create order")
        
        return Order(**result.data[0])
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating order: {str(e)}")

@router.get("/", response_model=List[Order])
async def get_orders(payload: dict = Depends(verify_jwt_token)):
    """Get all orders for the authenticated user"""
    try:
        supabase = get_supabase_client()
        customer_id = payload["sub"]
        
        result = supabase.table("orders").select("*").eq("customer_id", customer_id).execute()
        
        return [Order(**order) for order in result.data]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching orders: {str(e)}")

@router.get("/{order_id}", response_model=Order)
async def get_order(order_id: str, payload: dict = Depends(verify_jwt_token)):
    """Get a specific order by order ID"""
    try:
        supabase = get_supabase_client()
        customer_id = payload["sub"]
        
        result = supabase.table("orders").select("*").eq("order_id", order_id).eq("customer_id", customer_id).execute()
        
        if not result.data:
            raise HTTPException(status_code=404, detail="Order not found")
        
        return Order(**result.data[0])
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching order: {str(e)}")

@router.delete("/{order_id}")
async def delete_order(order_id: str, payload: dict = Depends(verify_jwt_token)):
    """Delete an order (only if it was created recently)"""
    try:
        supabase = get_supabase_client()
        customer_id = payload["sub"]
        
        # Check if order exists and belongs to user
        existing_order = supabase.table("orders").select("*").eq("order_id", order_id).eq("customer_id", customer_id).execute()
        
        if not existing_order.data:
            raise HTTPException(status_code=404, detail="Order not found")
        
        order_data = existing_order.data[0]
        order_created = datetime.fromisoformat(order_data["created_at"].replace("Z", "+00:00"))
        
        # Only allow deletion of orders created within the last hour
        if datetime.now(order_created.tzinfo) - order_created > timedelta(hours=1):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only delete orders created within the last hour"
            )
        
        # Delete order
        supabase.table("orders").delete().eq("order_id", order_id).execute()
        
        return {"message": "Order deleted successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting order: {str(e)}")

# Analytics endpoints
@router.get("/analytics/mumbai-earnings-last-month")
async def get_mumbai_earnings_last_month():
    """Total earnings of restaurants in Mumbai last month"""
    try:
        supabase = get_supabase_client()
        
        # Query for Mumbai earnings last month
        start_date = (datetime.utcnow() - timedelta(days=30)).strftime("%Y-%m-%d")
        end_date = datetime.utcnow().strftime("%Y-%m-%d")
        
        # First, let's check what data exists
        debug_orders = supabase.table("orders").select("*").limit(5).execute()
        debug_payments = supabase.table("payments").select("*").limit(5).execute()
        debug_restaurants = supabase.table("restaurants").select("*").eq("area", "Mumbai").execute()
        
        # Check orders in Mumbai area
        mumbai_orders = supabase.table("orders").select(
            "total_amount, created_at, restaurants!inner(restaurant_name, area)"
        ).eq("restaurants.area", "Mumbai").execute()
        
        # Check successful payments
        successful_payments = supabase.table("payments").select("*").eq("status", "pass").execute()
        
        # Main query for Mumbai earnings last month
        result = supabase.table("orders").select(
            "total_amount, created_at, restaurants!inner(restaurant_name, area), payments!inner(status)"
        ).eq("restaurants.area", "Mumbai").eq("payments.status", "pass").gte("created_at", start_date).lt("created_at", end_date).execute()
        
        total_earnings = sum(order["total_amount"] for order in result.data)
        
        return {
            "area": "Mumbai",
            "period": "last_month",
            "total_earnings": total_earnings,
            "order_count": len(result.data),
            "start_date": start_date,
            "end_date": end_date,
            "debug_info": {
                "total_orders_in_db": len(debug_orders.data) if debug_orders.data else 0,
                "total_payments_in_db": len(debug_payments.data) if debug_payments.data else 0,
                "mumbai_restaurants": len(debug_restaurants.data) if debug_restaurants.data else 0,
                "mumbai_orders_total": len(mumbai_orders.data) if mumbai_orders.data else 0,
                "successful_payments_total": len(successful_payments.data) if successful_payments.data else 0,
                "sample_orders": debug_orders.data[:3] if debug_orders.data else [],
                "sample_payments": debug_payments.data[:3] if debug_payments.data else [],
                "mumbai_restaurants_list": [r["restaurant_name"] for r in debug_restaurants.data] if debug_restaurants.data else []
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching Mumbai earnings: {str(e)}")

@router.get("/analytics/debug-mumbai")
async def debug_mumbai_analytics():
    """Debug endpoint to understand Mumbai analytics data flow"""
    try:
        supabase = get_supabase_client()
        
        # Get all data without complex joins
        all_orders = supabase.table("orders").select("*").execute()
        all_payments = supabase.table("payments").select("*").execute()
        all_restaurants = supabase.table("restaurants").select("*").execute()
        
        # Check specific conditions
        mumbai_restaurants = supabase.table("restaurants").select("*").eq("area", "Mumbai").execute()
        successful_payments = supabase.table("payments").select("*").eq("status", "pass").execute()
        
        # Check date ranges
        current_time = datetime.utcnow()
        one_month_ago = current_time - timedelta(days=30)
        one_week_ago = current_time - timedelta(days=7)
        
        return {
            "message": "Mumbai Analytics Debug Information",
            "data_counts": {
                "total_orders": len(all_orders.data) if all_orders.data else 0,
                "total_payments": len(all_payments.data) if all_payments.data else 0,
                "total_restaurants": len(all_restaurants.data) if all_restaurants.data else 0,
                "mumbai_restaurants": len(mumbai_restaurants.data) if mumbai_restaurants.data else 0,
                "successful_payments": len(successful_payments.data) if successful_payments.data else 0
            },
            "sample_data": {
                "orders": all_orders.data[:3] if all_orders.data else [],
                "payments": all_payments.data[:3] if all_payments.data else [],
                "restaurants": all_restaurants.data[:3] if all_restaurants.data else [],
                "mumbai_restaurants": mumbai_restaurants.data[:3] if mumbai_restaurants.data else []
            },
            "date_analysis": {
                "current_time": current_time.isoformat(),
                "one_month_ago": one_month_ago.isoformat(),
                "one_week_ago": one_week_ago.isoformat(),
                "date_format_used": "YYYY-MM-DD"
            },
            "potential_issues": [
                "Check if orders table has data",
                "Check if payments table has data with status='pass'",
                "Check if restaurants table has Mumbai area entries",
                "Check if order timestamps match the date range",
                "Check if the complex join query is working"
            ]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error in debug endpoint: {str(e)}")

@router.get("/analytics/veg-earnings-bangalore")
async def get_veg_earnings_bangalore():
    """Get earnings from vegetarian food items in Bangalore"""
    try:
        supabase = get_supabase_client()
        
        result = supabase.table("orders").select(
            "total_amount, food_item, restaurants!inner(area)"
        ).eq("restaurants.area", "Bangalore").in_("food_item", ["veg manchurian", "veg fried rice"]).execute()
        
        total_earnings = sum(order["total_amount"] for order in result.data)
        
        return {
            "area": "Bangalore",
            "food_type": "vegetarian",
            "total_earnings": total_earnings,
            "order_count": len(result.data),
            "food_items": ["veg manchurian", "veg fried rice"]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching veg earnings: {str(e)}")

@router.get("/analytics/top-customers", response_model=List[CustomerOrderCount])
async def get_top_customers(limit: int = Query(3, ge=1, le=10)):
    """Top customers with most orders placed"""
    try:
        supabase = get_supabase_client()
        
        # Query for top customers by order count
        result = supabase.table("orders").select(
            "customer_id, customers!inner(name)"
        ).execute()
        
        # Count orders per customer
        customer_counts = {}
        for order in result.data:
            customer_id = order["customer_id"]
            customer_name = order["customers"]["name"]
            if customer_id not in customer_counts:
                customer_counts[customer_id] = {"customer_name": customer_name, "order_count": 0}
            customer_counts[customer_id]["order_count"] += 1
        
        # Sort by order count and return top N
        sorted_customers = sorted(customer_counts.values(), key=lambda x: x["order_count"], reverse=True)
        
        return [CustomerOrderCount(**customer) for customer in sorted_customers[:limit]]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching top customers: {str(e)}")

@router.get("/analytics/daily-revenue", response_model=List[DailyRevenue])
async def get_daily_revenue(days: int = Query(7, ge=1, le=30)):
    """Daily revenue for past N days per city"""
    try:
        supabase = get_supabase_client()
        
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # Query for daily revenue by area
        result = supabase.table("orders").select(
            "total_amount, created_at, restaurants!inner(area)"
        ).gte("created_at", start_date.strftime("%Y-%m-%d")).execute()
        
        # Process results by date and area
        daily_revenue = {}
        for order in result.data:
            order_date = order["created_at"][:10]  # Extract date part
            area = order["restaurants"]["area"]
            key = (order_date, area)
            
            if key not in daily_revenue:
                daily_revenue[key] = {"date": order_date, "area": area, "revenue": 0}
            daily_revenue[key]["revenue"] += order["total_amount"]
        
        return [DailyRevenue(**revenue) for revenue in daily_revenue.values()]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching daily revenue: {str(e)}")

@router.get("/analytics/restaurant/{restaurant_id}/summary", response_model=List[RestaurantOrderSummary])
async def get_restaurant_order_summary(restaurant_id: str):
    """Orders summary for a specific restaurant"""
    try:
        supabase = get_supabase_client()
        
        # Query for restaurant orders by item
        result = supabase.table("orders").select(
            "food_item, quantity"
        ).eq("restaurant_id", restaurant_id).execute()
        
        # Count orders by food item
        item_counts = {}
        for order in result.data:
            food_item = order["food_item"]
            if food_item not in item_counts:
                item_counts[food_item] = {"food_item": food_item, "count": 0}
            item_counts[food_item]["count"] += order["quantity"]
        
        return [RestaurantOrderSummary(**item) for item in item_counts.values()]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching restaurant summary: {str(e)}")
