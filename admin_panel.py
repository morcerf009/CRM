"""
Shines Hub CRM - Main Administration Panel
"""
import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timedelta
import plotly.express as px

st.set_page_config(layout="wide", page_title="Shines Hub CRM")

API_URL = "http://127.0.0.1:8000"

# --- AUTH STATE ---
if "token" not in st.session_state:
    st.session_state.token = None
if "role" not in st.session_state:
    st.session_state.role = None
if "username" not in st.session_state:
    st.session_state.username = None


def login(username, password):
    try:
        res = requests.post(
            f"{API_URL}/login",
            json={"username": username, "password": password},
            timeout=10
        )
        if res.status_code == 200:
            data = res.json()
            st.session_state.token = data["access_token"]
            st.session_state.role = data["role"]
            st.session_state.username = username
            return True, "Success"
        else:
            try:
                error_data = res.json()
                detail = error_data.get("detail", "Invalid credentials")
            except Exception:
                detail = f"Server Error {res.status_code}: {res.text[:100]}"
            return False, detail
    except requests.exceptions.ConnectionError:
        return False, "Backend server is not running. Please start uvicorn."
    except Exception as e:
        return False, f"Unexpected error: {str(e)}"


def logout():
    st.session_state.token = None
    st.session_state.role = None
    st.session_state.username = None
    st.rerun()


def get_auth_headers():
    if st.session_state.token:
        return {"Authorization": f"Bearer {st.session_state.token}"}
    return {}

# Fetch clients once for dropdowns


def fetch_data(endpoint):
    try:
        res = requests.get(f"{API_URL}{endpoint}", headers=get_auth_headers())
        if res.status_code == 200:
            return res.json()
    except BaseException:
        pass
    return []


# --- LOGIN SCREEN ---
if not st.session_state.token:
    st.title("💼 Shines Hub CRM Login")
    
    login_tab1, login_tab2, login_tab3 = st.tabs(["🛡️ Admin Login", "✅ Verifier Login", "🚀 Sales Login"])
    
    with login_tab1:
        st.subheader("Admin Access")
        with st.form("admin_login_form"):
            username = st.text_input("Admin Email")
            password = st.text_input("Password", type="password", key="admin_pass")
            if st.form_submit_button("Login as Admin"):
                success, message = login(username, password)
                if success:
                    if st.session_state.role == "admin":
                        st.success("Admin Login successful!")
                        st.rerun()
                    else:
                        st.error("Access Denied: You are not an Admin.")
                        logout()
                else:
                    st.error(f"Login failed: {message}")
                    
    with login_tab2:
        st.subheader("Verifier Access")
        with st.form("verifier_login_form"):
            username = st.text_input("Verifier Email")
            password = st.text_input("Password", type="password", key="verifier_pass")
            if st.form_submit_button("Login as Verifier"):
                success, message = login(username, password)
                if success:
                    if st.session_state.role == "verifier":
                        st.success(f"Verifier Login successful! {message}")
                        st.rerun()
                    else:
                        st.error("Access Denied: You are not a Verifier.")
                        logout()
                else:
                    st.error(f"Login failed: {message}")
                    
    with login_tab3:
        st.subheader("Sales Team Access")
        with st.form("sales_login_form"):
            username = st.text_input("Sales Email")
            password = st.text_input("Password", type="password", key="sales_pass")
            if st.form_submit_button("Login as Sales Agent"):
                success, message = login(username, password)
                if success:
                    if st.session_state.role == "sales":
                        st.success("Sales Login successful!")
                        st.rerun()
                    else:
                        st.error("Access Denied: You are not in Sales.")
                        logout()
                else:
                    st.error(f"Login failed: {message}")
                    
    st.stop()

# --- CORE APPLICATION ---
col_title, col_logout = st.columns([5, 1])
with col_title:
    st.title("💼 Shines Hub Agency CRM")
with col_logout:
    st.write(
        f"Logged in as: **{st.session_state.username}** ({st.session_state.role})")
    if st.button("Logout"):
        logout()

clients = fetch_data("/clients")
clients_dict = {c["client_name"]: c for c in clients} if clients else {}

if st.session_state.role == "admin":
    tab1, tab2, tab2_align, tab3, tab4, tab5 = st.tabs(
        ["📊 Dashboard", "➕ Add Sale", "🔗 Align Leads", "💸 Weekly Payouts", "🏢 Manage Clients", "👥 Manage Staff"])
elif st.session_state.role == "verifier":
    tab_verifier = st.tabs(["✅ Verifier Dashboard"])[0]
elif st.session_state.role == "sales":
    tab_sales = st.tabs(["🚀 Sales Portal - Submit Lead"])[0]
else:
    st.error("Invalid role configuration.")
    st.stop()

# Fetch clients once for dropdowns


def fetch_data(endpoint):
    try:
        res = requests.get(f"{API_URL}{endpoint}")
        if res.status_code == 200:
            return res.json()
    except BaseException:
        pass
    return []


clients = fetch_data("/clients")
clients_dict = {c["client_name"]: c for c in clients} if clients else {}

# --- TAB 1: Dashboard (Admin) ---
if st.session_state.role == "admin":
    with tab1:
        st.header("Executive Dashboard")
        analytics = fetch_data("/analytics/dashboard")

        if analytics:
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("💰 Total Commission (All Time)",
                        f"${analytics.get('total_commission', 0):,.2f}")
            col2.metric("🟡 Outstanding Commission",
                        f"${analytics.get('outstanding_commission', 0):,.2f}")
            col3.metric("🏆 Top Client", analytics.get('top_client', 'N/A'))
            col4.metric(
                "📈 Total Sales Recorded", len(
                    analytics.get(
                        'bookings', [])))

            bookings = analytics.get('bookings', [])
            if bookings:
                df = pd.DataFrame(bookings)
                df['client_name'] = df['clients'].apply(
                    lambda x: x.get('client_name') if isinstance(
                        x, dict) else 'Unknown')

                st.divider()
                col_chart1, col_chart2 = st.columns(2)
                with col_chart1:
                    st.subheader("Commission by Client")
                    fig1 = px.pie(df, values='commission_amount',
                                  names='client_name', hole=0.4)
                    st.plotly_chart(fig1, use_container_width=True)

                with col_chart2:
                    st.subheader("Payout Status")
                    status_counts = df.groupby('payout_status')[
                        'commission_amount'].sum().reset_index()
                    fig2 = px.bar(
                        status_counts,
                        x='payout_status',
                        y='commission_amount',
                        color='payout_status',
                        text_auto='.2s')
                    st.plotly_chart(fig2, use_container_width=True)

# --- TAB 2: Add Sale (Admin) ---
if st.session_state.role == "admin":
    with tab2:
        st.header("Log a Booking (Sale)")
        if not clients_dict:
            st.warning("Please add a client first in the 'Manage Clients' tab.")
        else:
            with st.form("add_sale_form"):
                selected_client = st.selectbox(
                    "Client (Dealer)", list(
                        clients_dict.keys()))
                col1, col2 = st.columns(2)
                customer_name = col1.text_input("Customer Name (Optional)")
                phone = col2.text_input("Phone Number (Optional)")

                col_amount, col_comm = st.columns(2)
                sale_amount = col_amount.number_input(
                    "Sale Amount ($)", min_value=0.0, format="%.2f")

                # Default commission
                default_comm = clients_dict[selected_client]['default_commission_percent'] if selected_client else 0.0
                commission_percent = col_comm.number_input(
                    "Commission %", value=float(default_comm), min_value=0.0)

                col_date, col_status = st.columns(2)
                appointment_date = col_date.date_input(
                    "Appointment Date", datetime.today())
                job_status = col_status.selectbox(
                    "Job Status", [
                        "Scheduled", "Completed", "Cancelled", "No Show"])

                if st.form_submit_button("Add Sale"):
                    payload = {
                        "client_id": clients_dict[selected_client]['id'],
                        "customer_name": customer_name,
                        "phone": phone,
                        "sale_amount": sale_amount,
                        "commission_percent": commission_percent,
                        "appointment_date": str(appointment_date),
                        "job_status": job_status
                    }
                    res = requests.post(
                        f"{API_URL}/bookings",
                        json=payload,
                        headers=get_auth_headers())
                    if res.status_code == 200:
                        st.success("Sale logged successfully!")
                    else:
                        st.error(f"Error logging sale: {res.text}")

            st.subheader("Recent Bookings")
            recent_bookings = fetch_data("/bookings")
            if recent_bookings:
                df_b = pd.DataFrame(recent_bookings)
                df_b['client_name'] = df_b['clients'].apply(
                    lambda x: x.get('client_name') if isinstance(x, dict) else '')
                st.dataframe(df_b[['client_name',
                                   'customer_name',
                                   'sale_amount',
                                   'commission_amount',
                                   'appointment_date',
                                   'job_status',
                                   'payout_status']])

                st.divider()
                st.subheader("Manage Existing Sale")
                booking_options = {
                    f"{b['client_name']} - {b['customer_name']} (${b['sale_amount']}) on {b['appointment_date']}": b['id'] for idx,
                    b in df_b.iterrows()}
                selected_booking_str = st.selectbox(
                    "Select Sale to Manage", [""] + list(booking_options.keys()))
                if selected_booking_str:
                    selected_booking_id = booking_options[selected_booking_str]
                    col_s1, col_s2 = st.columns(2)
                    with col_s1:
                        new_job_status = st.selectbox(
                            "Update Job Status", [
                                "Scheduled", "Completed", "Cancelled", "No Show"])
                        if st.button("Update Sale Status"):
                            res = requests.put(
                                f"{API_URL}/bookings/{selected_booking_id}/status",
                                json={
                                    "job_status": new_job_status},
                                headers=get_auth_headers())
                            if res.status_code == 200:
                                st.success("Sale status updated!")
                                st.rerun()
                            else:
                                st.error("Failed to update status.")
                    with col_s2:
                        if st.button("Delete Sale", type="primary"):
                            res = requests.delete(
                                f"{API_URL}/bookings/{selected_booking_id}",
                                headers=get_auth_headers())
                            if res.status_code == 200:
                                st.success("Sale deleted!")
                                st.rerun()
                            else:
                                st.error("Failed to delete sale.")

# --- TAB 2_ALIGN: Align Leads (Admin) ---
if st.session_state.role == "admin":
    with tab2_align:
        st.header("Align Verified Leads to Clients")
        st.write("Assign a dealer (Client) and commission to verified but unassigned leads.")
        
        all_bookings = fetch_data("/bookings")
        verified_leads = [b for b in all_bookings if b.get('job_status') == 'Verified' and not b.get('client_id')]
        
        if verified_leads:
            df_vl = pd.DataFrame(verified_leads)
            st.dataframe(df_vl[['agent_name', 'customer_name', 'price', 'appointment_date', 'plan']])
            
            st.divider()
            with st.form("align_lead_form"):
                lead_options = {f"{b['agent_name']} - {b['customer_name']} (${b.get('price', 0)})": b['id'] for b in verified_leads}
                selected_lead_str = st.selectbox("Select Lead to Align", list(lead_options.keys()))
                
                selected_client = st.selectbox("Assign to Client (Dealer)", list(clients_dict.keys()))
                
                col_a1, col_a2 = st.columns(2)
                final_sale_amount = col_a1.number_input("Final Sale Amount ($)", min_value=0.0, value=float(next(b.get('price', 0.0) for b in verified_leads if b['id'] == lead_options[selected_lead_str])))
                
                default_comm = clients_dict[selected_client]['default_commission_percent'] if selected_client else 0.0
                final_comm_percent = col_a2.number_input("Commission %", value=float(default_comm), min_value=0.0)
                
                if st.form_submit_button("Confirm Alignment"):
                    res = requests.put(f"{API_URL}/bookings/{lead_options[selected_lead_str]}/align", json={
                        "client_id": clients_dict[selected_client]['id'],
                        "commission_percent": final_comm_percent,
                        "sale_amount": final_sale_amount
                    }, headers=get_auth_headers())
                    
                    if res.status_code == 200:
                        st.success("Lead successfully aligned to client!")
                        st.rerun()
                    else:
                        st.error("Failed to align lead.")
        else:
            st.info("No verified, unaligned leads found.")

# --- TAB 3: Weekly Payouts (Admin) ---
if st.session_state.role == "admin":
    with tab3:
        st.header("Weekly Payout Generator")
        if not clients_dict:
            st.warning("Please add a client first.")
        else:
            st.write(
                "Generate a payout for unpaid **Completed** jobs within a time period.")
            with st.form("payout_form"):
                payout_client = st.selectbox(
                    "Select Client", list(
                        clients_dict.keys()))
                col_start, col_end = st.columns(2)
                today = datetime.today()
                start_of_week = today - timedelta(days=today.weekday())
                week_start = col_start.date_input("Week Start", start_of_week)
                week_end = col_end.date_input(
                    "Week End", start_of_week + timedelta(days=6))

                if st.form_submit_button("Generate Payout for Period"):
                    payload = {
                        "client_id": clients_dict[payout_client]['id'],
                        "week_start_date": str(week_start),
                        "week_end_date": str(week_end)
                    }
                    res = requests.post(
                        f"{API_URL}/payouts/generate",
                        json=payload,
                        headers=get_auth_headers())
                    if res.status_code == 200:
                        data = res.json()
                        st.success(
                            f"Generated Payout: ${data.get('total_commission', 0):.2f} across {data.get('bookings_included', 0)} bookings.")
                    else:
                        st.error(
                            f"Error generating payout: {res.json().get('detail', res.text)}")

            st.subheader("Payout History")
            payouts = fetch_data("/payouts")
            if payouts:
                df_p = pd.DataFrame(payouts)
                df_p['client_name'] = df_p['clients'].apply(
                    lambda x: x.get('client_name') if isinstance(x, dict) else '')
                st.dataframe(df_p[['client_name',
                                   'week_start_date',
                                   'week_end_date',
                                   'total_commission',
                                   'payout_status',
                                   'payout_date']])

# --- TAB 4: Manage Clients (Admin) ---
if st.session_state.role == "admin":
    with tab4:
        st.header("Manage Clients")
        with st.form("add_client"):
            st.subheader("Add New Dealer/Client")
            col_cname, col_carea = st.columns(2)
            c_name = col_cname.text_input("Client Name")
            c_area = col_carea.text_input("Area/Region")

            col_ccomm, col_ccycle = st.columns(2)
            c_comm = col_ccomm.number_input(
                "Default Commission %",
                min_value=0.0,
                max_value=100.0,
                value=10.0)
            c_cycle = col_ccycle.selectbox(
                "Payout Cycle", [
                    "Weekly", "Bi-Weekly", "Monthly"])

            if st.form_submit_button("Save Client"):
                res = requests.post(f"{API_URL}/clients", json={
                    "client_name": c_name,
                    "area": c_area,
                    "default_commission_percent": c_comm,
                    "payout_cycle": c_cycle
                }, headers=get_auth_headers())
                if res.status_code == 200:
                    st.success("Client added successfully! Please refresh.")
                else:
                    st.error(f"Error adding client: {res.text}")

        if clients:
            st.subheader("Registered Clients")
            st.dataframe(pd.DataFrame(clients)[
                         ['client_name', 'area', 'default_commission_percent', 'payout_cycle', 'active_status']])

            st.divider()
            st.subheader("Manage Existing Client")
            client_options = {c['client_name']: c['id'] for c in clients}
            selected_client_str = st.selectbox("Select Client to Manage", [
                                               ""] + list(client_options.keys()))
            if selected_client_str:
                selected_client_id = client_options[selected_client_str]
                client_data = next(
                    (c for c in clients if c['id'] == selected_client_id), {})

                c1, c2 = st.columns(2)
                with c1:
                    current_status = client_data.get('active_status', True)
                    new_status = st.checkbox("Active Status", value=current_status)
                    if st.button("Update Client Status"):
                        res = requests.put(
                            f"{API_URL}/clients/{selected_client_id}/status",
                            json={
                                "active_status": new_status},
                            headers=get_auth_headers())
                        if res.status_code == 200:
                            st.success("Client status updated!")
                            st.rerun()
                        else:
                            st.error("Failed to update client status.")
                with c2:
                    if st.button("Delete Client", type="primary"):
                        res = requests.delete(
                            f"{API_URL}/clients/{selected_client_id}",
                            headers=get_auth_headers())
                        if res.status_code == 200:
                            st.success("Client deleted!")
                            st.rerun()
                        else:
                            st.error("Failed to delete client.")

# --- TAB 5: Manage Staff (Admin) ---
if st.session_state.role == "admin":
    with tab5:
        st.header("Manage Verifier Accounts")
        
        with st.form("add_verifier"):
            st.subheader("Add New Verifier")
            v_col1, v_col2 = st.columns(2)
            new_v_name = v_col1.text_input("Full Name")
            new_v_email = v_col2.text_input("Email Address")
            v_col3, v_col4 = st.columns(2)
            new_v_pass = v_col3.text_input("Temporary Password", type="password")
            new_v_role = v_col4.selectbox("Role", ["verifier", "sales"])
            
            if st.form_submit_button("Create User"):
                if new_v_name and new_v_email and new_v_pass:
                    endpoint = f"/users/{new_v_role}"
                    res = requests.post(f"{API_URL}{endpoint}", json={
                        "name": new_v_name,
                        "email": new_v_email,
                        "password": new_v_pass
                    }, headers=get_auth_headers())
                    
                    if res.status_code == 200:
                        st.success("Verifier account created successfully!")
                        st.rerun()
                    else:
                        st.error(f"Error: {res.json().get('detail', 'Could not create user.')}")
                else:
                    st.warning("Please fill in all fields.")
                    
        st.divider()
        st.subheader("Active Staff (Verifiers & Sales)")
        verifiers = fetch_data("/users/verifiers") # Updated to get all non-admin staff later
        if verifiers:
            df_v = pd.DataFrame(verifiers)
            st.dataframe(df_v[['name', 'email', 'role', 'created_at']])
            
            st.write("Delete a Staff Member")
            verifier_options = {f"{v['role'].capitalize()}: {v['name']} ({v['email']})": v['id'] for v in verifiers}
            selected_v_str = st.selectbox("Select Staff to Remove", [""] + list(verifier_options.keys()))
            
            if selected_v_str:
                selected_v_id = verifier_options[selected_v_str]
                if st.button("Delete Verifier Account", type="primary"):
                    res = requests.delete(f"{API_URL}/users/verifier/{selected_v_id}", headers=get_auth_headers())
                    if res.status_code == 200:
                        st.success("Verifier deleted!")
                        st.rerun()
                    else:
                        st.error("Failed to delete verifier.")
        else:
            st.info("No verifiers found.")

# --- TAB SALES: Submit Lead (Sales Agent) ---
if st.session_state.role == "sales":
    with tab_sales:
        st.header("Submit New Lead")
        with st.form("sales_lead_form"):
            col1, col2, col3 = st.columns(3)
            sale_date = col1.date_input("Date of Sale/Lead Generation", datetime.today())
            agent_name = col2.text_input("Agent Name", value=st.session_state.username)
            supervisors = col3.text_input("Supervisors")
            
            st.subheader("Customer Details")
            c_col1, c_col2 = st.columns(2)
            customer_name = c_col1.text_input("Customer Name")
            contact_number = c_col2.text_input("Contact Number")
            customer_address = st.text_input("Customer Address")
            
            loc_col1, loc_col2, loc_col3 = st.columns(3)
            city = loc_col1.text_input("CITY")
            state = loc_col2.text_input("STATE")
            zip_code = loc_col3.text_input("ZIP CODE")
            
            st.subheader("Appointment & Plan")
            app_col1, app_col2, app_col3, app_col4 = st.columns(4)
            app_date = app_col1.date_input("Appointment Date", datetime.today() + timedelta(days=1))
            app_time = app_col2.text_input("Appointment Time (e.g. 2:00 PM)")
            price = app_col3.number_input("PRICE ($)", min_value=0.0, format="%.2f")
            plan = app_col4.text_input("Plan")
            
            comments = st.text_area("COMMENTS")
            
            if st.form_submit_button("Submit Lead for Verification"):
                if customer_name and contact_number:
                    payload = {
                        "sale_date": str(sale_date),
                        "customer_name": customer_name,
                        "customer_address": customer_address,
                        "city": city,
                        "state": state,
                        "zip_code": zip_code,
                        "contact_number": contact_number,
                        "appointment_date": str(app_date),
                        "appointment_time": app_time,
                        "price": price,
                        "plan": plan,
                        "comments": comments,
                        "supervisors": supervisors,
                        "agent_name": agent_name,
                        "job_status": "Pending Verification"
                    }
                    res = requests.post(f"{API_URL}/bookings", json=payload, headers=get_auth_headers())
                    if res.status_code == 200:
                        st.success("Lead submitted successfully! Our verifiers will review it shortly.")
                    else:
                        st.error(f"Failed to submit lead: {res.text}")
                else:
                    st.warning("Customer Name and Contact Number are required.")

if st.session_state.role == "verifier":
    with tab_verifier:
        st.write("Manage upcoming jobs, add notes, and mark them verified.")
        
        recent_bookings = fetch_data("/bookings")
        if recent_bookings:
            # Filter for bookings assigned to this role or needing verification
            df_b = pd.DataFrame(recent_bookings)
            df_b['client_name'] = df_b['clients'].apply(
                lambda x: x.get('client_name') if isinstance(x, dict) else 'Pending Alignment')
            
            # Verifiers prioritize leads needing verification
            pending_leads = df_b[df_b['job_status'] == 'Pending Verification']
            regular_jobs = df_b[df_b['job_status'] != 'Pending Verification']
            
            if not pending_leads.empty:
                st.subheader("⚠️ Leads Awaiting Verification")
                st.dataframe(pending_leads[['agent_name', 'customer_name', 'contact_number', 'city', 'appointment_date', 'job_status']])
            
            # Verifiers only see fields relevant to their job
            display_cols = ['client_name', 'customer_name', 'appointment_date', 'job_status', 'notes']
            # Ensure notes column exists in dataframe, fill if not
            if 'notes' not in df_b.columns:
                df_b['notes'] = ""
                
            st.dataframe(df_b[display_cols])
            
            st.divider()
            st.subheader("Update Job")
            
            # Filter options just to make it easy to select
            booking_options = {
                f"{b['client_name']} - {b['customer_name']} on {b['appointment_date']}": b['id'] for idx, b in df_b.iterrows()
            }
            
            selected_booking_str = st.selectbox(
                "Select Appointment to Manage", [""] + list(booking_options.keys())
            )
            
            if selected_booking_str:
                selected_booking_id = booking_options[selected_booking_str]
                v_col1, v_col2 = st.columns(2)
                
                with v_col1:
                    new_v_status = st.selectbox(
                        "Update Verification Status", 
                        ["Verified", "Not Reachable", "Cancelled"]
                    )
                    if st.button("Update Status"):
                        res = requests.put(
                            f"{API_URL}/bookings/{selected_booking_id}/status",
                            json={"job_status": new_v_status},
                            headers=get_auth_headers()
                        )
                        if res.status_code == 200:
                            st.success("Status Updated!")
                            st.rerun()
                        else:
                            st.error(f"Error checking status: {res.json().get('detail')}")
                            
                with v_col2:
                    new_note = st.text_area("Add/Update Note")
                    if st.button("Save Note"):
                        res = requests.put(
                            f"{API_URL}/bookings/{selected_booking_id}/notes",
                            json={"notes": new_note},
                            headers=get_auth_headers()
                        )
                        if res.status_code == 200:
                            st.success("Note Saved!")
                            st.rerun()
                        else:
                            st.error("Failed to save note.")
        else:
            st.info("No bookings available.")

