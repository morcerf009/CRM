import os
from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from supabase import create_client
from dotenv import load_dotenv
from passlib.context import CryptContext
from jose import JWTError, jwt
import bcrypt

load_dotenv()

app = FastAPI(title="Shines Hub CRM API")

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")
supabase = create_client(url, key)

# --- CONFIGURATION ---
SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("JWT_SECRET_KEY not found in environment variables")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 # 24 hours

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def verify_password(plain_password, hashed_password):
    try:
        if not plain_password or not hashed_password:
            return False
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
    except Exception as e:
        print(f"Bcrypt verify error: {e}")
        return False

def get_password_hash(password):
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        role: str = payload.get("role")
        if email is None or role is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    # Normally fetch user from DB to ensure they still exist, but we can trust the token for now
    return {"email": email, "role": role}

def require_admin(current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return current_user

class LoginRequest(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    role: str

@app.post("/login", response_model=Token)
def login_for_access_token(login_data: LoginRequest):
    try:
        user_res = supabase.table("users").select("*").eq("email", login_data.username).execute()
        users = user_res.data
    except Exception as e:
        raise HTTPException(status_code=500, detail="Database connection error")
        
    if not users:
        raise HTTPException(status_code=401, detail="Incorrect email or password")
        
    user = users[0]
    stored_hash = user.get("password_hash")
    
    if not verify_password(login_data.password, stored_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
        
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["email"], "role": user["role"]}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer", "role": user["role"]}

# --- SCHEMAS ---
class UserCreate(BaseModel):
    name: str
    email: str
    password: str

class ClientCreate(BaseModel):
    client_name: str
    area: str
    default_commission_percent: float
    payout_cycle: str = "Weekly"

class ClientStatusUpdate(BaseModel):
    active_status: bool

class BookingCreate(BaseModel):
    client_id: Optional[str] = None
    customer_name: Optional[str] = None
    customer_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    contact_number: Optional[str] = None
    sale_date: Optional[str] = None
    appointment_date: str
    appointment_time: Optional[str] = None
    price: float = 0.0
    plan: Optional[str] = None
    comments: Optional[str] = None
    supervisors: Optional[str] = None
    agent_name: Optional[str] = None
    
    # Financials (set during alignment or for direct admin entry)
    sale_amount: Optional[float] = 0.0
    commission_percent: Optional[float] = 0.0
    job_status: str = "Pending Verification"

class BookingAlignRequest(BaseModel):
    client_id: str
    commission_percent: float
    sale_amount: float

class BookingStatusUpdate(BaseModel):
    job_status: str

@app.post("/users/sales")
def create_sales_role(user: UserCreate, current_user: dict = Depends(require_admin)):
    hashed_password = get_password_hash(user.password)
    new_user = {
        "name": user.name,
        "email": user.email,
        "password_hash": hashed_password,
        "role": "sales"
    }
    try:
        res = supabase.table("users").insert(new_user).execute()
        return {"status": "success", "user_id": res.data[0]['id']}
    except Exception as e:
        raise HTTPException(status_code=400, detail="User already exists or database error")

@app.post("/users/verifier")
def create_verifier_role(user: UserCreate, current_user: dict = Depends(require_admin)):
    hashed_password = get_password_hash(user.password)
    new_user = {
        "name": user.name,
        "email": user.email,
        "password_hash": hashed_password,
        "role": "verifier"
    }
    try:
        res = supabase.table("users").insert(new_user).execute()
        return {"status": "success", "user_id": res.data[0]['id']}
    except Exception as e:
        raise HTTPException(status_code=400, detail="User already exists or database error")

@app.get("/users/verifiers")
def get_staff(current_user: dict = Depends(require_admin)):
    res = supabase.table("users").select("id, name, email, role, created_at").neq("role", "admin").execute()
    return res.data

@app.delete("/users/verifier/{user_id}")
def delete_verifier(user_id: str, current_user: dict = Depends(require_admin)):
    res = supabase.table("users").delete().eq("id", user_id).execute()
    return res.data

@app.post("/clients")
def create_client(client: ClientCreate, current_user: dict = Depends(require_admin)):
    res = supabase.table("clients").insert(client.model_dump()).execute()
    return res.data

@app.get("/clients")
def get_clients(current_user: dict = Depends(get_current_user)):
    res = supabase.table("clients").select("*").execute()
    return res.data

@app.put("/clients/{client_id}/status")
def update_client_status(client_id: str, status_data: ClientStatusUpdate, current_user: dict = Depends(require_admin)):
    res = supabase.table("clients").update({"active_status": status_data.active_status}).eq("id", client_id).execute()
    return res.data

@app.delete("/clients/{client_id}")
def delete_client(client_id: str, current_user: dict = Depends(require_admin)):
    res = supabase.table("clients").delete().eq("id", client_id).execute()
    return res.data

@app.post("/bookings")
def add_booking(booking: BookingCreate, current_user: dict = Depends(get_current_user)):
    data = booking.model_dump()
    
    # If added by an admin directly, they might provide financials
    if current_user['role'] == 'admin':
        if data.get('sale_amount') and data.get('commission_percent'):
            data['commission_amount'] = data['sale_amount'] * (data['commission_percent'] / 100)
    else:
        # Sales team or Verifiers don't set financials
        data['sale_amount'] = 0.0
        data['commission_percent'] = 0.0
        data['commission_amount'] = 0.0
        
    data['payout_status'] = "Unpaid"
    
    # Map 'price' to 'sale_amount' if not set
    if data.get('price') and not data.get('sale_amount'):
        data['sale_amount'] = data['price']
    
    res = supabase.table("bookings").insert(data).execute()
    return res.data

@app.put("/bookings/{booking_id}/align")
def align_booking(booking_id: str, align_data: BookingAlignRequest, current_user: dict = Depends(require_admin)):
    commission_amount = align_data.sale_amount * (align_data.commission_percent / 100)
    
    update_data = {
        "client_id": align_data.client_id,
        "commission_percent": align_data.commission_percent,
        "sale_amount": align_data.sale_amount,
        "commission_amount": commission_amount,
        "job_status": "Scheduled" # Once aligned, it's ready for completion
    }
    
    res = supabase.table("bookings").update(update_data).eq("id", booking_id).execute()
    return res.data

@app.get("/bookings")
def get_bookings(current_user: dict = Depends(get_current_user)):
    # Verifiers and Admins can get bookings, but we might hide financial info later, handled by frontend for simplicity
    res = supabase.table("bookings").select("*, clients(client_name)").execute()
    return res.data

class BookingNoteUpdate(BaseModel):
    notes: str
    
@app.put("/bookings/{booking_id}/notes")
def update_booking_notes(booking_id: str, note_data: BookingNoteUpdate, current_user: dict = Depends(get_current_user)):
    res = supabase.table("bookings").update({"notes": note_data.notes}).eq("id", booking_id).execute()
    return res.data

@app.put("/bookings/{booking_id}/status")
def update_booking_status(booking_id: str, status_data: BookingStatusUpdate, current_user: dict = Depends(get_current_user)):
    if current_user['role'] == 'verifier':
        # Verifiers can only set specific statuses
        if status_data.job_status not in ["Verified", "Not Reachable", "Cancelled"]:
            raise HTTPException(status_code=400, detail="Invalid status for verifier")
            
    res = supabase.table("bookings").update({"job_status": status_data.job_status}).eq("id", booking_id).execute()
    return res.data

@app.delete("/bookings/{booking_id}")
def delete_booking(booking_id: str, current_user: dict = Depends(require_admin)):
    res = supabase.table("bookings").delete().eq("id", booking_id).execute()
    return res.data

@app.get("/payouts")
def get_payouts(current_user: dict = Depends(require_admin)):
    res = supabase.table("payouts").select("*, clients(client_name)").execute()
    return res.data

class PayoutGenerate(BaseModel):
    client_id: str
    week_start_date: str
    week_end_date: str

@app.post("/payouts/generate")
def generate_payout(payout: PayoutGenerate, current_user: dict = Depends(require_admin)):
    client_id = payout.client_id
    start_date = payout.week_start_date
    end_date = payout.week_end_date
    
    # 1. Fetch unpaid, completed bookings for this client in the date range
    bookings_res = supabase.table("bookings").select("*") \
        .eq("client_id", client_id) \
        .eq("payout_status", "Unpaid") \
        .eq("job_status", "Completed") \
        .gte("appointment_date", start_date) \
        .lte("appointment_date", end_date) \
        .execute()
        
    bookings = bookings_res.data
    if not bookings:
        raise HTTPException(status_code=400, detail="No unpaid completed bookings found for this period.")
        
    # 2. Calculate total commission
    total_commission = sum(b['commission_amount'] for b in bookings)
    
    # 3. Create payout record
    payout_data = {
        "client_id": client_id,
        "week_start_date": start_date,
        "week_end_date": end_date,
        "total_commission": total_commission,
        "payout_status": "Pending",
        "payout_date": str(datetime.now().date())
    }
    payout_res = supabase.table("payouts").insert(payout_data).execute()
    payout_id = payout_res.data[0]['id']
    
    # 4. Update bookings to mark as 'Included in Weekly Payout' and link payout_id
    for b in bookings:
        supabase.table("bookings").update({
            "payout_status": "Included in Weekly Payout",
            "payout_id": payout_id
        }).eq("id", b['id']).execute()
        
    return {"status": "Payout generated", "payout_id": payout_id, "total_commission": total_commission, "bookings_included": len(bookings)}

@app.get("/analytics/dashboard")
def get_dashboard_analytics(current_user: dict = Depends(require_admin)):
    # 1. Total Commission Earned (All Time)
    # 2. Outstanding Commission
    # 3. Top Client
    bookings_res = supabase.table("bookings").select("commission_amount, payout_status, appointment_date, clients(client_name)").execute()
    bookings = bookings_res.data
    
    total_commission = 0.0
    outstanding_commission = 0.0
    client_commissions = {}
    
    for b in bookings:
        amt = b.get('commission_amount', 0)
        total_commission += amt
        
        if b.get('payout_status') == "Unpaid":
            outstanding_commission += amt
            
        client = b.get('clients')
        if client:
            client_name = client.get('client_name', 'Unknown')
            client_commissions[client_name] = client_commissions.get(client_name, 0.0) + amt
            
    top_client = max(client_commissions, key=client_commissions.get) if client_commissions else "N/A"
    
    return {
        "total_commission": total_commission,
        "outstanding_commission": outstanding_commission,
        "top_client": top_client,
        "bookings": bookings
    }
