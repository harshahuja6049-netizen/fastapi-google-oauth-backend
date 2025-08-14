from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from ..database import get_supabase_client
from ..models import Restaurant, RestaurantCreate
from ..jwt_utils import verify_jwt_token

router = APIRouter(prefix="/restaurants", tags=["Restaurants"])

@router.get("/", response_model=List[Restaurant])
async def get_restaurants(area: str = None):
    """Get all restaurants, optionally filtered by area"""
    try:
        supabase = get_supabase_client()
        
        if area:
            # Validate area
            valid_areas = ["Mumbai", "Bangalore"]
            if area not in valid_areas:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid area. Must be one of: {', '.join(valid_areas)}"
                )
            result = supabase.table("restaurants").select("*").eq("area", area).execute()
        else:
            result = supabase.table("restaurants").select("*").execute()
        
        return [Restaurant(**restaurant) for restaurant in result.data]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching restaurants: {str(e)}")

@router.get("/{restaurant_id}", response_model=Restaurant)
async def get_restaurant(restaurant_id: str):
    """Get a specific restaurant by ID"""
    try:
        supabase = get_supabase_client()
        
        result = supabase.table("restaurants").select("*").eq("restaurant_id", restaurant_id).execute()
        
        if not result.data:
            raise HTTPException(status_code=404, detail="Restaurant not found")
        
        return Restaurant(**result.data[0])
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching restaurant: {str(e)}")

@router.post("/", response_model=Restaurant)
async def create_restaurant(restaurant: RestaurantCreate, payload: dict = Depends(verify_jwt_token)):
    """Create a new restaurant (admin only)"""
    try:
        supabase = get_supabase_client()
        
        # Validate area
        valid_areas = ["Mumbai", "Bangalore"]
        if restaurant.area not in valid_areas:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid area. Must be one of: {', '.join(valid_areas)}"
            )
        
        # Check if restaurant with same name in same area already exists
        existing = supabase.table("restaurants").select("restaurant_id").eq("restaurant_name", restaurant.restaurant_name).eq("area", restaurant.area).execute()
        
        if existing.data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Restaurant with this name already exists in this area"
            )
        
        # Create restaurant
        result = supabase.table("restaurants").insert(restaurant.dict()).execute()
        
        if not result.data:
            raise HTTPException(status_code=500, detail="Failed to create restaurant")
        
        return Restaurant(**result.data[0])
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating restaurant: {str(e)}")

@router.put("/{restaurant_id}", response_model=Restaurant)
async def update_restaurant(
    restaurant_id: str, 
    restaurant: RestaurantCreate, 
    payload: dict = Depends(verify_jwt_token)
):
    """Update a restaurant (admin only)"""
    try:
        supabase = get_supabase_client()
        
        # Validate area
        valid_areas = ["Mumbai", "Bangalore"]
        if restaurant.area not in valid_areas:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid area. Must be one of: {', '.join(valid_areas)}"
            )
        
        # Check if restaurant exists
        existing = supabase.table("restaurants").select("restaurant_id").eq("restaurant_id", restaurant_id).execute()
        
        if not existing.data:
            raise HTTPException(status_code=404, detail="Restaurant not found")
        
        # Check if new name/area combination conflicts with existing restaurants
        if restaurant.restaurant_name != existing.data[0].get("restaurant_name") or restaurant.area != existing.data[0].get("area"):
            conflict_check = supabase.table("restaurants").select("restaurant_id").eq("restaurant_name", restaurant.restaurant_name).eq("area", restaurant.area).execute()
            if conflict_check.data:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Restaurant with this name already exists in this area"
                )
        
        # Update restaurant
        result = supabase.table("restaurants").update(restaurant.dict()).eq("restaurant_id", restaurant_id).execute()
        
        if not result.data:
            raise HTTPException(status_code=500, detail="Failed to update restaurant")
        
        return Restaurant(**result.data[0])
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating restaurant: {str(e)}")

@router.delete("/{restaurant_id}")
async def delete_restaurant(restaurant_id: str, payload: dict = Depends(verify_jwt_token)):
    """Delete a restaurant (admin only)"""
    try:
        supabase = get_supabase_client()
        
        # Check if restaurant exists
        existing = supabase.table("restaurants").select("restaurant_id").eq("restaurant_id", restaurant_id).execute()
        
        if not existing.data:
            raise HTTPException(status_code=404, detail="Restaurant not found")
        
        # Check if restaurant has any orders
        orders_check = supabase.table("orders").select("order_id").eq("restaurant_id", restaurant_id).execute()
        
        if orders_check.data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete restaurant with existing orders"
            )
        
        # Delete restaurant
        supabase.table("restaurants").delete().eq("restaurant_id", restaurant_id).execute()
        
        return {"message": "Restaurant deleted successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting restaurant: {str(e)}")

@router.get("/area/{area}", response_model=List[Restaurant])
async def get_restaurants_by_area(area: str):
    """Get all restaurants in a specific area"""
    try:
        supabase = get_supabase_client()
        
        # Validate area
        valid_areas = ["Mumbai", "Bangalore"]
        if area not in valid_areas:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid area. Must be one of: {', '.join(valid_areas)}"
            )
        
        result = supabase.table("restaurants").select("*").eq("area", area).execute()
        
        return [Restaurant(**restaurant) for restaurant in result.data]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching restaurants by area: {str(e)}")

@router.get("/search/{name}")
async def search_restaurants(name: str):
    """Search restaurants by name (case-insensitive)"""
    try:
        supabase = get_supabase_client()
        
        # Note: Supabase doesn't support ILIKE directly, so we'll use a simple contains search
        # For production, you might want to use full-text search or implement a more sophisticated search
        result = supabase.table("restaurants").select("*").execute()
        
        # Filter results by name (case-insensitive)
        matching_restaurants = []
        for restaurant in result.data:
            if name.lower() in restaurant["restaurant_name"].lower():
                matching_restaurants.append(Restaurant(**restaurant))
        
        return matching_restaurants
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error searching restaurants: {str(e)}")
