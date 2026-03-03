# Shines Hub CRM

A robust, multi-role CRM system built for commission-based agencies. This application facilitates lead generation, verification, and client alignment within a unified ecosystem.

## Features

- **Multi-Role Access Control**: 
  - **Admin**: Full system control, client management, staff oversight, and lead alignment.
  - **Verifier**: Specialized interface for lead confirmation and vetting.
  - **Sales**: Streamlined lead submission portal with detailed criteria tracking.
- **Lead Lifecycle Management**: Comprehensive 3-step workflow from submission to verification and client assignment.
- **Reporting & Analytics**: Executive-level dashboards with real-time conversion and performance metrics.
- **Commission Tracking**: Integrated logic for calculating and managing variable commission structures.

## Tech Stack

- **Backend**: FastAPI (Python)
- **Frontend**: Streamlit
- **Database**: Supabase (PostgreSQL)
- **Authentication**: JWT & Bcrypt

## Installation

1. Clone the repository:
   ```bash
   git clone <your-repo-url>
   cd shineshub-crm
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment variables in a `.env` file:
   ```env
   SUPABASE_URL=your_url
   SUPABASE_KEY=your_key
   JWT_SECRET_KEY=your_secret_key
   ```

4. Run the application:
   - Start the Backend: `uvicorn main:app --reload`
   - Start the Frontend: `streamlit run admin_panel.py`

## License

Personal project by [Your Name].
