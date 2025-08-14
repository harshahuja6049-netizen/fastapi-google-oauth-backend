from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum

# Enums
class PaymentStatus(str, Enum):
    pass_status = "pass"
    fail_status = "fail"

class PaymentType(str, Enum):
    upi = "UPI"
    card = "card"

class FoodItem(str, Enum):
    veg_manchurian = "veg manchurian"
    chicken_manchurian = "chicken manchurian"
    veg_fried_rice = "veg fried rice"
    chicken_noodles = "chicken noodles"

class Area(str, Enum):
    mumbai = "Mumbai"
    bangalore = "Bangalore"
    
    @classmethod
    def _missing_(cls, value):
        """Handle case-insensitive matching"""
        if isinstance(value, str):
            for member in cls:
                if member.value.lower() == value.lower():
                    return member
        return None

# Base models
class CustomerBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    google_id: str = Field(..., min_length=1, max_length=255)
    age: Optional[int] = Field(None, gt=0, lt=150)

class CustomerCreate(CustomerBase):
    pass

class Customer(CustomerBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class RestaurantBase(BaseModel):
    restaurant_name: str = Field(..., min_length=1, max_length=255)
    area: str = Field(..., description="Area must be 'Mumbai' or 'Bangalore'")
    
    @validator('area')
    def validate_area(cls, v):
        valid_areas = ['Mumbai', 'Bangalore']
        if v not in valid_areas:
            raise ValueError(f'Area must be one of: {", ".join(valid_areas)}')
        return v

class RestaurantCreate(RestaurantBase):
    pass

class Restaurant(RestaurantBase):
    restaurant_id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class PaymentBase(BaseModel):
    customer_id: str
    status: PaymentStatus = PaymentStatus.fail_status
    payment_type: PaymentType
    amount: float = Field(..., gt=0)

class PaymentCreate(PaymentBase):
    pass

class Payment(PaymentBase):
    transaction_id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class OrderBase(BaseModel):
    customer_id: str
    food_item: FoodItem
    transaction_id: str
    restaurant_id: str
    quantity: int = Field(1, gt=0)
    total_amount: float = Field(..., gt=0)

class OrderCreate(OrderBase):
    pass

class Order(OrderBase):
    order_id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Response models for analytics
class CustomerOrderCount(BaseModel):
    customer_name: str
    order_count: int

class DailyRevenue(BaseModel):
    date: str
    area: str
    revenue: float

class RestaurantOrderSummary(BaseModel):
    food_item: str
    count: int

# Google OAuth models
class GoogleUserInfo(BaseModel):
    sub: str
    name: str
    given_name: Optional[str]
    family_name: Optional[str]
    picture: Optional[str]
    email: str
    email_verified: bool

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserLogin(BaseModel):
    google_id: str
    name: str
    email: str
    picture: Optional[str] = None
