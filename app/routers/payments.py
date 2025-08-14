from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from datetime import datetime, timedelta
from ..database import get_supabase_client
from ..models import Payment, PaymentCreate, PaymentStatus, PaymentType
from ..jwt_utils import verify_jwt_token

router = APIRouter(prefix="/payments", tags=["Payments"])

@router.post("/", response_model=Payment)
async def create_payment(
    payment: PaymentCreate, 
    payload: dict = Depends(verify_jwt_token),
    days_offset: int = -30
):
    """Create a new payment with configurable timestamp offset
    
    Args:
        payment: Payment data
        payload: JWT token payload
        days_offset: Days offset from current time (default: -30 for 1 month ago)
    """
    try:
        supabase = get_supabase_client()
        
        # Verify the customer_id matches the authenticated user
        if payment.customer_id != payload["sub"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only create payments for yourself"
            )
        
        # Calculate timestamp with configurable offset
        offset_time = datetime.utcnow() + timedelta(days=days_offset)
        timestamp = offset_time.isoformat() + "Z"
        
        # Prepare payment data with custom timestamps
        payment_data = payment.dict()
        payment_data.update({
            "created_at": timestamp,
            "updated_at": timestamp
        })
        
        # Create payment with custom timestamps
        result = supabase.table("payments").insert(payment_data).execute()
        
        if not result.data:
            raise HTTPException(status_code=500, detail="Failed to create payment")
        
        return Payment(**result.data[0])
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating payment: {str(e)}")

@router.get("/", response_model=List[Payment])
async def get_payments(payload: dict = Depends(verify_jwt_token)):
    """Get all payments for the authenticated user"""
    try:
        supabase = get_supabase_client()
        customer_id = payload["sub"]
        
        result = supabase.table("payments").select("*").eq("customer_id", customer_id).execute()
        
        return [Payment(**payment) for payment in result.data]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching payments: {str(e)}")

@router.get("/{transaction_id}", response_model=Payment)
async def get_payment(transaction_id: str, payload: dict = Depends(verify_jwt_token)):
    """Get a specific payment by transaction ID"""
    try:
        supabase = get_supabase_client()
        customer_id = payload["sub"]
        
        result = supabase.table("payments").select("*").eq("transaction_id", transaction_id).eq("customer_id", customer_id).execute()
        
        if not result.data:
            raise HTTPException(status_code=404, detail="Payment not found")
        
        return Payment(**result.data[0])
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching order: {str(e)}")

@router.put("/{transaction_id}/status", response_model=Payment)
async def update_payment_status(
    transaction_id: str, 
    status: PaymentStatus, 
    payload: dict = Depends(verify_jwt_token)
):
    """Update payment status (admin only or payment owner)"""
    try:
        supabase = get_supabase_client()
        customer_id = payload["sub"]
        
        # Check if payment exists and belongs to user
        existing_payment = supabase.table("payments").select("*").eq("transaction_id", transaction_id).eq("customer_id", customer_id).execute()
        
        if not existing_payment.data:
            raise HTTPException(status_code=404, detail="Payment not found")
        
        # Update payment status
        result = supabase.table("payments").update({"status": status}).eq("transaction_id", transaction_id).execute()
        
        if not result.data:
            raise HTTPException(status_code=500, detail="Failed to update payment status")
        
        return Payment(**result.data[0])
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating payment status: {str(e)}")

@router.delete("/{transaction_id}")
async def delete_payment(transaction_id: str, payload: dict = Depends(verify_jwt_token)):
    """Delete a payment (only if status is 'fail')"""
    try:
        supabase = get_supabase_client()
        customer_id = payload["sub"]
        
        # Check if payment exists and belongs to user
        existing_payment = supabase.table("payments").select("*").eq("transaction_id", transaction_id).eq("customer_id", customer_id).execute()
        
        if not existing_payment.data:
            raise HTTPException(status_code=404, detail="Payment not found")
        
        payment_data = existing_payment.data[0]
        if payment_data["status"] != "fail":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only delete failed payments"
            )
        
        # Delete payment
        supabase.table("payments").delete().eq("transaction_id", transaction_id).execute()
        
        return {"message": "Payment deleted successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting payment: {str(e)}")

@router.get("/customer/{customer_id}/successful")
async def get_successful_payments(customer_id: str, payload: dict = Depends(verify_jwt_token)):
    """Get all successful payments for a customer"""
    try:
        supabase = get_supabase_client()
        
        # Verify the customer_id matches the authenticated user
        if customer_id != payload["sub"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only view your own payments"
            )
        
        result = supabase.table("payments").select("*").eq("customer_id", customer_id).eq("status", "pass").execute()
        
        return [Payment(**payment) for payment in result.data]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching successful payments: {str(e)}")
