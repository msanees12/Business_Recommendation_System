
import streamlit as st
import pandas as pd
from pathlib import Path
from supabase import create_client
import hashlib
import hmac
import secrets
import re

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Business Recommendation System",
    page_icon="📊",
    layout="wide"
)

# --------------------------------------------------
# SECURE SUPABASE CONNECTION
# --------------------------------------------------

@st.cache_resource
def get_supabase_client():
    return create_client(
        st.secrets["supabase"]["url"],
        st.secrets["supabase"]["secret_key"]
    )

supabase = get_supabase_client()

# --------------------------------------------------
# MODERN DARK NAVY AND BLUE THEME
# --------------------------------------------------

st.markdown("""

<style>
.stApp {
    background: #080B12;
    color: #F8FAFC;
}

[data-testid="stHeader"] {
    background: #080B12;
}

[data-testid="stSidebar"] {
    background: #101522;
}

[data-testid="stSidebar"] * {
    color: #F8FAFC;
}

h1, h2, h3, h4 {
    color: #F8FAFC !important;
}

p, label, .stMarkdown {
    color: #CBD5E1;
}

[data-testid="stMetric"] {
    background: #171E2B;
    border: 1px solid #26364D;
    padding: 20px;
    border-radius: 14px;
}

[data-testid="stMetricValue"] {
    color: #00D9FF;
}

[data-testid="stMetricLabel"] {
    color: #CBD5E1;
}

.stButton > button,
.stFormSubmitButton > button {
    background: #2563EB;
    color: white;
    border: none;
    border-radius: 9px;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background: #00A9D6;
    color: white;
}

input, textarea, [data-baseweb="select"] > div {
    background: #171E2B;
    color: #F8FAFC;
}

[data-testid="stDataFrame"] {
    border: 1px solid #26364D;
    border-radius: 12px;
}

[data-testid="stAlert"] {
    border-radius: 10px;
}

a {
    color: #00D9FF !important;
}
</style>

""", unsafe_allow_html=True)


# LOGIN AND ROLE AUTHENTICATION
# --------------------------------------------------

import hashlib
import hmac


def verify_password(password: str, salt_hex: str, expected_hash: str) -> bool:
    """Verify a password against its PBKDF2-SHA256 hash in Streamlit Secrets."""
    try:
        calculated_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            310000
        ).hex()
        return hmac.compare_digest(calculated_hash, expected_hash)
    except (ValueError, TypeError):
        return False


def authenticate(username: str, password: str):
    """Authenticate existing and approved registered users."""

    # Preserve the existing Admin and User accounts.
    for role in ("admin", "user"):
        try:
            account = st.secrets["auth"][role]

            if (
                username == account["username"]
                and verify_password(
                    password,
                    account["salt"],
                    account["password_hash"]
                )
            ):
                return role

        except (KeyError, TypeError):
            continue

    # Check approved registered accounts in Supabase.
    try:
        response = (
            supabase.table("user_registrations")
            .select("username, password_hash, salt, status")
            .eq("username", username.strip())
            .eq("status", "approved")
            .limit(1)
            .execute()
        )

        if response.data:
            account = response.data[0]

            if verify_password(
                password,
                account["salt"],
                account["password_hash"]
            ):
                return "user"

    except Exception:
        return None

    return None



# --------------------------------------------------
# NEW USER REGISTRATION
# --------------------------------------------------

def register_new_user(full_name, email, username, password, confirm_password):

    full_name = full_name.strip()
    email = email.strip().lower()
    username = username.strip()

    if not full_name:
        return "Please enter your full name."

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return "Please enter a valid email address."

    if len(username) < 3:
        return "Username must contain at least 3 characters."

    if len(password) < 8:
        return "Password must contain at least 8 characters."

    if password != confirm_password:
        return "Passwords do not match."

    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        310000
    ).hex()

    try:
        supabase.table("user_registrations").insert({
            "full_name": full_name,
            "email": email,
            "username": username,
            "password_hash": password_hash,
            "salt": salt,
            "status": "pending"
        }).execute()

        return "SUCCESS: Registration submitted for admin approval."

    except Exception:
        return "Registration failed. Username or email may already exist."


if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "role" not in st.session_state:
    st.session_state.role = ""


if not st.session_state.authenticated:
    st.markdown(
        "<h1 style='text-align:center;color:#123B66;'>Business Recommendation System</h1>",
        unsafe_allow_html=True
    )
    st.markdown(
        "<p style='text-align:center;color:#52677F;'>Please sign in to continue to the business dashboard.</p>",
        unsafe_allow_html=True
    )

    left, center, right = st.columns([1, 1.4, 1])
    with center:
        with st.container(border=True):
            st.subheader("Welcome back")
            with st.form("login_form"):
                login_username = st.text_input("Username")
                login_password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign in", use_container_width=True)

            if submitted:
                role = authenticate(login_username.strip(), login_password)
                if role:
                    st.session_state.authenticated = True
                    st.session_state.username = login_username.strip()
                    st.session_state.role = role
                    st.rerun()
                else:
                    st.error("Incorrect username or password. Please try again.")

            st.markdown("---")
            st.subheader("Create an Account")
            st.write("New here? Register for an account below.")

            with st.form("registration_form"):

                registration_name = st.text_input("Full Name")
                registration_email = st.text_input("Email Address")
                registration_username = st.text_input("Choose Username")
                registration_password = st.text_input(
                    "Create Password",
                    type="password"
                )
                registration_confirm = st.text_input(
                    "Confirm Password",
                    type="password"
                )

                registration_submitted = st.form_submit_button(
                    "Create Account",
                    use_container_width=True
                )

            if registration_submitted:

                registration_result = register_new_user(
                    registration_name,
                    registration_email,
                    registration_username,
                    registration_password,
                    registration_confirm
                )

                if registration_result.startswith("SUCCESS:"):

                    st.success(registration_result)
                    st.info(
                        "Your account is awaiting Admin approval. "
                        "You can log in after your registration is approved."
                    )

                else:
                    st.error(registration_result)

    st.stop()


# --------------------------------------------------
# DATASET PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).parent
DATASET_DIR = BASE_DIR / "dataset"

SALES_PATH = DATASET_DIR / "final_business_dataset.csv"
CUSTOMER_PATH = DATASET_DIR / "customer_segments.csv"
RECOMMENDATION_PATH = DATASET_DIR / "product_recommendations.csv"


# --------------------------------------------------
# LOAD DATASETS
# --------------------------------------------------

@st.cache_data
def load_data():

    sales_df = pd.read_csv(
        SALES_PATH,
        parse_dates=["InvoiceDate"]
    )

    customer_df = pd.read_csv(CUSTOMER_PATH)

    recommendation_df = pd.read_csv(RECOMMENDATION_PATH)

    # Create Revenue column from Sales if it is missing
    if "Revenue" not in sales_df.columns:
        sales_df["Revenue"] = sales_df["Sales"]

    if "YearMonth" not in sales_df.columns:
        sales_df["YearMonth"] = (
            sales_df["InvoiceDate"].dt.to_period("M").astype(str)
        )

    return sales_df, customer_df, recommendation_df


try:

    sales_df, customer_df, recommendation_df = load_data()

except Exception as e:

    st.error("Unable to load project datasets.")
    st.write("Please check the dataset folder.")
    st.code(str(e))
    st.stop()


# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

st.sidebar.markdown("""
<div style="
    background:linear-gradient(135deg,#111827,#172554);
    padding:20px;
    border-radius:14px;
    border:1px solid #2563EB;
    text-align:center;
    margin-bottom:20px;">
    <div style="font-size:32px;">📊</div>
    <h3 style="color:#38BDF8;margin:5px 0;">
        BUSINESS AI
    </h3>
    <p style="color:#94A3B8;font-size:12px;margin:0;">
        INTELLIGENCE DASHBOARD
    </p>
</div>
""", unsafe_allow_html=True)

st.sidebar.markdown(f"""
<div style="
    background:#171E2B;
    border:1px solid #26364D;
    border-radius:12px;
    padding:15px;
    margin-bottom:15px;">
    <p style="color:#94A3B8;font-size:12px;margin:0;">
        SIGNED IN AS
    </p>
    <h4 style="color:#F8FAFC;margin:5px 0;">
        👤 {st.session_state.username}
    </h4>
    <span style="
        background:#123B70;
        color:#38BDF8;
        padding:4px 10px;
        border-radius:20px;
        font-size:11px;">
        {st.session_state.role.upper()}
    </span>
</div>
""", unsafe_allow_html=True)

if st.sidebar.button("🚪  Log out", use_container_width=True):
    st.session_state.authenticated = False
    st.session_state.username = ""
    st.session_state.role = ""
    st.rerun()

st.sidebar.markdown("---")

st.sidebar.markdown(
    "<p style='color:#38BDF8;font-weight:bold;'>MAIN NAVIGATION</p>",
    unsafe_allow_html=True
)

# Admin-only navigation option
navigation_options = [
    "Home",
    "Data Analysis",
    "Visualizations",
    "Customer Segmentation",
    "Product Recommendations",
    "Business Insights",
    "Download Reports"
]

if st.session_state.role == "admin":
    navigation_options.append("User Management")

page = st.sidebar.radio(
    "Navigation",
    navigation_options
)

st.sidebar.markdown("---")

st.sidebar.markdown("""
<div style="
    background:#171E2B;
    padding:12px;
    border-radius:10px;
    border:1px solid #26364D;">
    <p style="color:#94A3B8;font-size:12px;text-align:center;margin:0;">
        POWERED BY MACHINE LEARNING
    </p>
    <p style="color:#38BDF8;font-size:11px;text-align:center;margin:5px 0 0;">
        From Data to Decisions
    </p>
</div>
""", unsafe_allow_html=True)


# USER MANAGEMENT PAGE
# --------------------------------------------------

if page == "User Management":

    # Security check: only Admin can access this page.
    if st.session_state.role != "admin":
        st.error("Access denied. Admin privileges are required.")
        st.stop()

    st.markdown("""
        <div style="
            background: linear-gradient(120deg, #101B35, #123B70);
            padding: 28px;
            border-radius: 16px;
            margin-bottom: 25px;
            border: 1px solid #2563EB;
        ">
            <h1 style="color:#FFFFFF;margin:0;">
                User Management
            </h1>
            <p style="color:#CBD5E1;margin:8px 0 0 0;">
                Review and manage new account registrations.
            </p>
        </div>
    """, unsafe_allow_html=True)

    st.subheader("Registered Users")

    try:
        response = (
            supabase.table("user_registrations")
            .select("id, full_name, email, username, status, created_at")
            .order("created_at", desc=True)
            .execute()
        )

        registrations = response.data

        if registrations:

            registrations_df = pd.DataFrame(registrations)

            pending_count = sum(
                user["status"] == "pending"
                for user in registrations
            )

            approved_count = sum(
                user["status"] == "approved"
                for user in registrations
            )

            rejected_count = sum(
                user["status"] == "rejected"
                for user in registrations
            )

            col1, col2, col3 = st.columns(3)

            col1.metric("Pending", pending_count)
            col2.metric("Approved", approved_count)
            col3.metric("Rejected", rejected_count)

            st.markdown("---")

            st.dataframe(
                registrations_df[
                    ["full_name", "email", "username", "status", "created_at"]
                ],
                use_container_width=True,
                hide_index=True
            )

            st.markdown("---")
            st.subheader("Review Registration Requests")

            pending_users = [
                user for user in registrations
                if user["status"] == "pending"
            ]

            if pending_users:

                for user in pending_users:

                    with st.container(border=True):

                        st.markdown(f"**{user['full_name']}**")
                        st.write(f"Email: {user['email']}")
                        st.write(f"Username: {user['username']}")

                        approve_col, reject_col = st.columns(2)

                        with approve_col:
                            if st.button(
                                "Approve",
                                key=f"approve_{user['id']}",
                                use_container_width=True
                            ):

                                try:
                                    supabase.table(
                                        "user_registrations"
                                    ).update({
                                        "status": "approved"
                                    }).eq(
                                        "id", user["id"]
                                    ).eq(
                                        "status", "pending"
                                    ).execute()

                                    st.success(
                                        f"Account approved: {user['username']}"
                                    )
                                    st.rerun()

                                except Exception:
                                    st.error("Unable to approve this account.")

                        with reject_col:
                            if st.button(
                                "Reject",
                                key=f"reject_{user['id']}",
                                use_container_width=True
                            ):

                                try:
                                    supabase.table(
                                        "user_registrations"
                                    ).update({
                                        "status": "rejected"
                                    }).eq(
                                        "id", user["id"]
                                    ).eq(
                                        "status", "pending"
                                    ).execute()

                                    st.warning(
                                        f"Account rejected: {user['username']}"
                                    )
                                    st.rerun()

                                except Exception:
                                    st.error("Unable to reject this account.")

            else:
                st.info("There are no pending registrations.")

        else:
            st.info("No user registrations found.")

    except Exception as e:
        st.error("Unable to load registered users.")
        st.code(str(e))


# HOME PAGE
# --------------------------------------------------

if page == "Home":

    st.title("📊 Business Recommendation System")

    st.markdown("""
    <p style="color:#94A3B8; font-size:16px;">
    From Data to Decisions: The Power of Machine Learning in Business Recommendations
    </p>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div style="
        background:linear-gradient(110deg,#101B35,#123B70,#075985);
        padding:22px;
        border-radius:14px;
        border:1px solid #1677C8;
        margin:15px 0 25px 0;">
        <h3 style="color:#FFFFFF; margin:0;">
            Welcome to Your Business Intelligence Dashboard
        </h3>
        <p style="color:#BAE6FD; margin:8px 0 0 0;">
            Monitor performance, understand customers and discover business opportunities.
        </p>
    </div>
    """, unsafe_allow_html=True)

    total_revenue = sales_df["Revenue"].sum()
    total_orders = sales_df["InvoiceNo"].nunique()
    total_customers = sales_df["CustomerID"].nunique()
    total_products = sales_df["Description"].nunique()
    total_countries = sales_df["Country"].nunique()

    st.subheader("Business Performance Overview")

    def dashboard_card(label, value, accent):
        st.markdown(f"""
        <div style="
            background:#171E2B;
            border:1px solid #26364D;
            border-left:4px solid {accent};
            border-radius:12px;
            padding:20px;
            min-height:115px;
            margin-bottom:12px;">
            <p style="color:#94A3B8; font-size:14px; margin:0;">
                {label}
            </p>
            <h2 style="color:{accent}; margin:10px 0 0 0;">
                {value}
            </h2>
        </div>
        """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)

    with col1:
        dashboard_card("TOTAL REVENUE", f"£{total_revenue:,.2f}", "#00D9FF")

    with col2:
        dashboard_card("TOTAL ORDERS", f"{total_orders:,}", "#3B82F6")

    with col3:
        dashboard_card("TOTAL CUSTOMERS", f"{total_customers:,}", "#A78BFA")

    col4, col5, col6 = st.columns(3)

    with col4:
        dashboard_card("UNIQUE PRODUCTS", f"{total_products:,}", "#22D3EE")

    with col5:
        dashboard_card("COUNTRIES", f"{total_countries:,}", "#38BDF8")

    with col6:
        dashboard_card(
            "RECOMMENDATION RULES",
            f"{len(recommendation_df):,}",
            "#34D399"
        )

    st.markdown("---")

    st.subheader("Project Modules")

    modules = [
        ("📊", "Data Analysis", "Explore sales records and business performance."),
        ("📈", "Sales Visualizations", "Understand revenue trends and product performance."),
        ("👥", "Customer Segmentation", "Discover customer groups using K-Means clustering."),
        ("🛍️", "Product Recommendations", "Discover product associations using Apriori."),
        ("💡", "Business Insights", "Explore important business findings."),
        ("📥", "Download Reports", "Export project analysis and reports.")
    ]

    for row_start in range(0, len(modules), 3):
        cols = st.columns(3)

        for col, module in zip(cols, modules[row_start:row_start + 3]):
            icon, title, description = module

            with col:
                st.markdown(f"""
                <div style="
                    background:#171E2B;
                    border:1px solid #26364D;
                    border-radius:12px;
                    padding:18px;
                    min-height:145px;
                    margin-bottom:15px;">
                    <h2 style="margin:0;">{icon}</h2>
                    <h4 style="color:#38BDF8;">{title}</h4>
                    <p style="color:#CBD5E1; font-size:13px;">
                        {description}
                    </p>
                </div>
                """, unsafe_allow_html=True)


# DATA ANALYSIS PAGE
# --------------------------------------------------

elif page == "Data Analysis":

    st.markdown("""
        <div style="
            background: linear-gradient(120deg, #101B35, #123B70);
            padding: 28px;
            border-radius: 16px;
            margin-bottom: 25px;
            border: 1px solid #2563EB;
        ">
            <h1 style="color: #FFFFFF; margin: 0;">
                📊 Data Analysis
            </h1>
            <p style="color: #CBD5E1; margin: 8px 0 0 0;">
                Explore sales performance and business data.
            </p>
        </div>
    """, unsafe_allow_html=True)

    # COUNTRY FILTER
    st.markdown("### 🌍 Country Filter")

    available_countries = sorted(
        set(sales_df["Country"].dropna().unique().tolist()) | {"India"}
    )

    selected_country = st.selectbox(
        "Select Country",
        ["All Countries"] + available_countries
    )

    if selected_country == "All Countries":
        filtered_df = sales_df.copy()
    else:
        filtered_df = sales_df[
            sales_df["Country"] == selected_country
        ].copy()

    if filtered_df.empty:

        st.warning(
            f"No sales records are available for {selected_country} "
            "in the current dataset."
        )

        st.info(
            "India is included in the country dropdown, but the original "
            "Online Retail dataset may not contain Indian sales records."
        )

    else:

        total_revenue = filtered_df["Revenue"].sum()
        total_orders = filtered_df["InvoiceNo"].nunique()
        total_products = filtered_df["Description"].nunique()
        total_records = len(filtered_df)

        # METRIC CARDS
        st.markdown("### 📈 Business Performance")

        col1, col2, col3, col4 = st.columns(4)

        metrics = [
            (col1, "TOTAL REVENUE", f"£{total_revenue:,.2f}", "#00D9FF"),
            (col2, "TOTAL ORDERS", f"{total_orders:,}", "#60A5FA"),
            (col3, "UNIQUE PRODUCTS", f"{total_products:,}", "#A78BFA"),
            (col4, "TOTAL RECORDS", f"{total_records:,}", "#34D399")
        ]

        for column, label, value, accent in metrics:
            with column:
                st.markdown(f"""
                    <div style="
                        background: #171E2B;
                        padding: 20px 15px;
                        border-radius: 13px;
                        border: 1px solid #29364A;
                        border-top: 3px solid {accent};
                        min-height: 115px;
                    ">
                        <p style="
                            color: #94A3B8;
                            font-size: 11px;
                            font-weight: 700;
                            margin: 0;
                        ">{label}</p>
                        <h2 style="
                            color: #F8FAFC;
                            font-size: 23px;
                            margin: 12px 0 0 0;
                        ">{value}</h2>
                    </div>
                """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # DATASET PREVIEW
        st.markdown("### 📋 Sales Dataset Preview")

        st.caption(
            f"Showing the first 20 records from "
            f"{len(filtered_df):,} filtered records."
        )

        st.dataframe(
            filtered_df.head(20),
            use_container_width=True,
            hide_index=True
        )

        # DATASET INFORMATION
        st.markdown("### 🗂️ Dataset Information")

        info_col1, info_col2 = st.columns(2)

        with info_col1:
            st.markdown(f"""
                <div style="
                    background: #171E2B;
                    padding: 20px;
                    border-radius: 12px;
                    border: 1px solid #29364A;
                ">
                    <p style="color: #94A3B8; margin: 0;">
                        TOTAL RECORDS
                    </p>
                    <h2 style="color: #00D9FF; margin: 8px 0;">
                        {len(filtered_df):,}
                    </h2>
                </div>
            """, unsafe_allow_html=True)

        with info_col2:
            st.markdown(f"""
                <div style="
                    background: #171E2B;
                    padding: 20px;
                    border-radius: 12px;
                    border: 1px solid #29364A;
                ">
                    <p style="color: #94A3B8; margin: 0;">
                        TOTAL COLUMNS
                    </p>
                    <h2 style="color: #00D9FF; margin: 8px 0;">
                        {len(filtered_df.columns)}
                    </h2>
                </div>
            """, unsafe_allow_html=True)

        st.markdown("#### Available Columns")

        st.code(
            " | ".join(filtered_df.columns),
            language="text"
        )

# --------------------------------------------------


# VISUALIZATIONS PAGE
# --------------------------------------------------

elif page == "Visualizations":

    st.markdown("""
        <div style="
            background: linear-gradient(120deg, #101B35, #123B70);
            padding: 28px;
            border-radius: 16px;
            margin-bottom: 25px;
            border: 1px solid #2563EB;
        ">
            <h1 style="color: #FFFFFF; margin: 0;">
                📈 Sales Visualizations
            </h1>
            <p style="color: #CBD5E1; margin: 8px 0 0 0;">
                Understand business performance through interactive charts.
            </p>
        </div>
    """, unsafe_allow_html=True)

    st.markdown("### 📊 Monthly Revenue Analysis")

    monthly_revenue = (
        sales_df.groupby("YearMonth")["Revenue"]
        .sum()
        .sort_index()
    )

    chart_col1, chart_col2 = st.columns([3, 1])

    with chart_col1:
        st.markdown("""
            <div style="
                background: #171E2B;
                padding: 15px;
                border-radius: 12px;
                border: 1px solid #29364A;
            ">
                <p style="color: #00D9FF; font-weight: 600;">
                    Monthly Revenue Trend
                </p>
            </div>
        """, unsafe_allow_html=True)

        st.line_chart(
            monthly_revenue,
            color="#00D9FF",
            use_container_width=True
        )

    with chart_col2:
        st.markdown("""
            <div style="
                background: #171E2B;
                padding: 18px;
                border-radius: 12px;
                border: 1px solid #29364A;
            ">
                <p style="color: #94A3B8; font-size: 12px;">
                    TOTAL REVENUE
                </p>
                <h2 style="color: #00D9FF;">
                    £{:,.0f}
                </h2>
                <p style="color: #94A3B8; font-size: 12px;">
                    Across all months
                </p>
            </div>
        """.format(monthly_revenue.sum()), unsafe_allow_html=True)

    st.markdown("---")

    st.markdown("### 🏆 Top 10 Best-Selling Products")

    top_products = (
        sales_df.groupby("Description")["Quantity"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
    )

    st.markdown("""
        <div style="
            background: #171E2B;
            padding: 15px;
            border-radius: 12px;
            border: 1px solid #29364A;
        ">
            <p style="color: #60A5FA; font-weight: 600;">
                Products Ranked by Quantity Sold
            </p>
        </div>
    """, unsafe_allow_html=True)

    st.bar_chart(
        top_products,
        color="#3B82F6",
        use_container_width=True
    )

    st.markdown("---")

    st.markdown("### 🌍 Top 10 Countries by Revenue")

    top_countries = (
        sales_df.groupby("Country")["Revenue"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
    )

    st.markdown("""
        <div style="
            background: #171E2B;
            padding: 15px;
            border-radius: 12px;
            border: 1px solid #29364A;
        ">
            <p style="color: #00D9FF; font-weight: 600;">
                Countries Ranked by Revenue
            </p>
        </div>
    """, unsafe_allow_html=True)

    st.bar_chart(
        top_countries,
        color="#00D9FF",
        use_container_width=True
    )

# --------------------------------------------------


# CUSTOMER SEGMENTATION PAGE
# --------------------------------------------------

elif page == "Customer Segmentation":

    st.markdown("""
        <div style="
            background: linear-gradient(120deg, #101B35, #123B70);
            padding: 28px;
            border-radius: 16px;
            margin-bottom: 25px;
            border: 1px solid #2563EB;
        ">
            <h1 style="color: #FFFFFF; margin: 0;">
                👥 Customer Segmentation
            </h1>
            <p style="color: #CBD5E1; margin: 8px 0 0 0;">
                Discover customer groups using Machine Learning and K-Means.
            </p>
        </div>
    """, unsafe_allow_html=True)

    st.markdown("### 🧠 Understanding Customer Groups")

    st.info(
        "The K-Means clustering algorithm groups customers "
        "based on their purchasing behaviour."
    )

    if "Improved_Cluster" not in customer_df.columns:

        st.error("Improved_Cluster column is missing.")

    else:

        segment_counts = (
            customer_df["Improved_Cluster"]
            .value_counts()
        )

        total_customers = len(customer_df)
        total_segments = len(segment_counts)

        # SUMMARY METRICS
        st.markdown("### 📊 Segmentation Overview")

        col1, col2, col3 = st.columns(3)

        metrics = [
            (col1, "TOTAL CUSTOMERS", f"{total_customers:,}", "#00D9FF"),
            (col2, "CUSTOMER SEGMENTS", f"{total_segments:,}", "#60A5FA"),
            (col3, "LARGEST SEGMENT", f"{segment_counts.max():,}", "#34D399")
        ]

        for column, label, value, accent in metrics:
            with column:
                st.markdown(f"""
                    <div style="
                        background: #171E2B;
                        padding: 20px;
                        border-radius: 13px;
                        border: 1px solid #29364A;
                        border-top: 3px solid {accent};
                    ">
                        <p style="
                            color: #94A3B8;
                            font-size: 11px;
                            font-weight: 700;
                            margin: 0;
                        ">{label}</p>
                        <h2 style="
                            color: #F8FAFC;
                            margin: 12px 0 0 0;
                        ">{value}</h2>
                    </div>
                """, unsafe_allow_html=True)

        st.markdown("---")

        # SEGMENT DISTRIBUTION
        st.markdown("### 📈 Customer Segment Distribution")

        st.caption(
            "Number of customers belonging to each segment."
        )

        st.bar_chart(
            segment_counts,
            color="#00D9FF",
            use_container_width=True
        )

        st.markdown("---")

        # SEGMENT DETAILS
        st.markdown("### 🎯 Customer Segment Details")

        for segment, count in segment_counts.items():

            percentage = (
                count / total_customers * 100
                if total_customers else 0
            )

            st.markdown(f"""
                <div style="
                    background: #171E2B;
                    padding: 16px 20px;
                    border-radius: 12px;
                    border: 1px solid #29364A;
                    margin-bottom: 12px;
                ">
                    <div style="
                        display: flex;
                        justify-content: space-between;
                        gap: 12px;
                        flex-wrap: wrap;
                    ">
                        <span style="
                            color: #F8FAFC;
                            font-weight: 600;
                        ">{segment}</span>
                        <span style="
                            color: #00D9FF;
                            font-weight: 600;
                        ">{count:,} customers ({percentage:.2f}%)</span>
                    </div>
                    <div style="
                        background: #29364A;
                        height: 8px;
                        border-radius: 8px;
                        margin-top: 12px;
                        overflow: hidden;
                    ">
                        <div style="
                            background: linear-gradient(90deg, #2563EB, #00D9FF);
                            width: {percentage:.2f}%;
                            height: 8px;
                            border-radius: 8px;
                        "></div>
                    </div>
                </div>
            """, unsafe_allow_html=True)

        st.markdown("---")

        # CUSTOMER DATASET
        st.markdown("### 📋 Customer Segmentation Dataset")

        st.caption(
            f"Complete customer dataset containing "
            f"{len(customer_df):,} records."
        )

        st.dataframe(
            customer_df,
            use_container_width=True,
            hide_index=True
        )

# --------------------------------------------------


# PRODUCT RECOMMENDATIONS PAGE
# --------------------------------------------------

elif page == "Product Recommendations":

    st.markdown("""
        <div style="
            background: linear-gradient(120deg, #101B35, #123B70);
            padding: 28px;
            border-radius: 16px;
            margin-bottom: 25px;
            border: 1px solid #2563EB;
        ">
            <h1 style="color: #FFFFFF; margin: 0;">
                🛍️ Product Recommendations
            </h1>
            <p style="color: #CBD5E1; margin: 8px 0 0 0;">
                Discover products frequently purchased together using Apriori.
            </p>
        </div>
    """, unsafe_allow_html=True)

    st.markdown("### 🧠 Intelligent Product Suggestions")

    st.info(
        "Select a product to discover related products using "
        "association rules generated by the Apriori algorithm."
    )

    # Match the original Apriori association-rule columns
    recommendation_df = recommendation_df.rename(
        columns={
            "antecedents": "Product",
            "consequents": "Recommended_Product"
        }
    )

    required_columns = [
        "Product",
        "Recommended_Product",
        "confidence",
        "lift"
    ]

    if not all(
        column in recommendation_df.columns
        for column in required_columns
    ):

        st.error("Required recommendation columns are missing.")

    else:

        product_list = sorted(
            recommendation_df["Product"]
            .dropna()
            .unique()
            .tolist()
        )

        st.markdown("### 🔍 Select Your Product")

        selected_product = st.selectbox(
            "Choose a product",
            product_list
        )

        if st.button(
            "✨ Get Recommendations",
            use_container_width=True
        ):

            results = recommendation_df[
                recommendation_df["Product"] == selected_product
            ].copy()

            results = (
                results.sort_values(
                    by=["confidence", "lift"],
                    ascending=False
                )
                .drop_duplicates(
                    subset=["Recommended_Product"]
                )
                .head(5)
            )

            if results.empty:

                st.warning("No recommendations found.")

            else:

                st.success("Recommended products found!")

                # RECOMMENDATION SUMMARY
                st.markdown("### 📊 Recommendation Summary")

                col1, col2, col3 = st.columns(3)

                best_confidence = results["confidence"].max() * 100
                best_lift = results["lift"].max()

                metrics = [
                    (col1, "PRODUCT SELECTED", "1", "#00D9FF"),
                    (col2, "RECOMMENDATIONS FOUND", str(len(results)), "#60A5FA"),
                    (col3, "BEST CONFIDENCE", f"{best_confidence:.2f}%", "#34D399")
                ]

                for column, label, value, accent in metrics:
                    with column:
                        st.markdown(f"""
                            <div style="
                                background: #171E2B;
                                padding: 18px;
                                border-radius: 12px;
                                border: 1px solid #29364A;
                                border-top: 3px solid {accent};
                            ">
                                <p style="
                                    color: #94A3B8;
                                    font-size: 11px;
                                    font-weight: 700;
                                    margin: 0;
                                ">{label}</p>
                                <h2 style="
                                    color: #F8FAFC;
                                    margin: 10px 0 0 0;
                                ">{value}</h2>
                            </div>
                        """, unsafe_allow_html=True)

                st.markdown("---")

                # RECOMMENDATION CARDS
                st.markdown("### 🎯 Recommended Products")

                for index, (_, row) in enumerate(results.iterrows(), 1):

                    confidence = row["confidence"] * 100
                    lift = row["lift"]

                    st.markdown(f"""
                        <div style="
                            background: #171E2B;
                            padding: 20px;
                            border-radius: 13px;
                            border: 1px solid #29364A;
                            border-left: 4px solid #00D9FF;
                            margin-bottom: 14px;
                        ">
                            <h4 style="
                                color: #00D9FF;
                                margin: 0 0 12px 0;
                            ">
                                Recommendation #{index}
                            </h4>
                            <p style="
                                color: #F8FAFC;
                                font-size: 17px;
                                font-weight: 600;
                                margin: 0 0 15px 0;
                            ">
                                {row["Recommended_Product"]}
                            </p>
                            <span style="
                                color: #60A5FA;
                                margin-right: 25px;
                            ">
                                Confidence: {confidence:.2f}%
                            </span>
                            <span style="color: #34D399;">
                                Lift: {lift:.2f}
                            </span>
                        </div>
                    """, unsafe_allow_html=True)

                st.markdown("---")

                # RECOMMENDATION TABLE
                st.markdown("### 📋 Recommendation Details")

                display_results = results[
                    [
                        "Recommended_Product",
                        "confidence",
                        "lift"
                    ]
                ].copy()

                display_results["confidence"] = (
                    display_results["confidence"] * 100
                ).round(2)

                display_results["lift"] = (
                    display_results["lift"]
                ).round(2)

                display_results.columns = [
                    "Recommended Product",
                    "Confidence (%)",
                    "Lift"
                ]

                st.dataframe(
                    display_results,
                    use_container_width=True,
                    hide_index=True
                )

# --------------------------------------------------


# BUSINESS INSIGHTS PAGE
# --------------------------------------------------

elif page == "Business Insights":

    st.markdown("""
        <div style="
            background: linear-gradient(120deg, #101B35, #123B70);
            padding: 28px;
            border-radius: 16px;
            margin-bottom: 25px;
            border: 1px solid #2563EB;
        ">
            <h1 style="color: #FFFFFF; margin: 0;">
                💡 Business Insights
            </h1>
            <p style="color: #CBD5E1; margin: 8px 0 0 0;">
                Transform sales data into meaningful business decisions.
            </p>
        </div>
    """, unsafe_allow_html=True)

    # BUSINESS CALCULATIONS
    top_product = (
        sales_df.groupby("Description")["Quantity"]
        .sum()
        .idxmax()
    )

    top_country = (
        sales_df.groupby("Country")["Revenue"]
        .sum()
        .idxmax()
    )

    best_month = (
        sales_df.groupby("YearMonth")["Revenue"]
        .sum()
        .idxmax()
    )

    total_revenue = sales_df["Revenue"].sum()
    total_orders = sales_df["InvoiceNo"].nunique()

    average_order_value = (
        total_revenue / total_orders
        if total_orders > 0 else 0
    )

    # KPI CARDS
    st.markdown("### 📊 Business Performance Overview")

    col1, col2, col3 = st.columns(3)

    metrics = [
        (col1, "TOTAL REVENUE", f"£{total_revenue:,.2f}", "#00D9FF"),
        (col2, "TOTAL ORDERS", f"{total_orders:,}", "#60A5FA"),
        (col3, "AVERAGE ORDER VALUE", f"£{average_order_value:,.2f}", "#34D399")
    ]

    for column, label, value, accent in metrics:
        with column:
            st.markdown(f"""
                <div style="
                    background: #171E2B;
                    padding: 20px;
                    border-radius: 13px;
                    border: 1px solid #29364A;
                    border-top: 3px solid {accent};
                    min-height: 115px;
                ">
                    <p style="
                        color: #94A3B8;
                        font-size: 11px;
                        font-weight: 700;
                        margin: 0;
                    ">{label}</p>
                    <h2 style="
                        color: #F8FAFC;
                        font-size: 23px;
                        margin: 12px 0 0 0;
                    ">{value}</h2>
                </div>
            """, unsafe_allow_html=True)

    st.markdown("---")

    # KEY BUSINESS FINDINGS
    st.markdown("### 🏆 Important Business Findings")

    finding_col1, finding_col2 = st.columns(2)

    with finding_col1:
        st.markdown(f"""
            <div style="
                background: #171E2B;
                padding: 22px;
                border-radius: 13px;
                border: 1px solid #29364A;
                border-left: 4px solid #00D9FF;
                margin-bottom: 15px;
            ">
                <p style="color: #94A3B8; margin: 0;">
                    🏆 TOP-SELLING PRODUCT
                </p>
                <h3 style="color: #F8FAFC; margin-bottom: 0;">
                    {top_product}
                </h3>
            </div>
        """, unsafe_allow_html=True)

        st.markdown(f"""
            <div style="
                background: #171E2B;
                padding: 22px;
                border-radius: 13px;
                border: 1px solid #29364A;
                border-left: 4px solid #60A5FA;
            ">
                <p style="color: #94A3B8; margin: 0;">
                    🌍 HIGHEST REVENUE COUNTRY
                </p>
                <h3 style="color: #F8FAFC; margin-bottom: 0;">
                    {top_country}
                </h3>
            </div>
        """, unsafe_allow_html=True)

    with finding_col2:
        st.markdown(f"""
            <div style="
                background: #171E2B;
                padding: 22px;
                border-radius: 13px;
                border: 1px solid #29364A;
                border-left: 4px solid #34D399;
                margin-bottom: 15px;
            ">
                <p style="color: #94A3B8; margin: 0;">
                    📅 BEST REVENUE MONTH
                </p>
                <h3 style="color: #F8FAFC; margin-bottom: 0;">
                    {best_month}
                </h3>
            </div>
        """, unsafe_allow_html=True)

        st.markdown("""
            <div style="
                background: #171E2B;
                padding: 22px;
                border-radius: 13px;
                border: 1px solid #29364A;
            ">
                <p style="color: #94A3B8; margin: 0;">
                    🤖 ANALYTICS APPROACH
                </p>
                <h3 style="color: #F8FAFC; margin-bottom: 0;">
                    Data-Driven Decisions
                </h3>
            </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # BUSINESS RECOMMENDATIONS
    st.markdown("### 🚀 Business Recommendations")

    recommendations = [
        ("01", "Promote Best-Selling Products",
         "Focus marketing campaigns on products with strong sales performance."),
        ("02", "Retain At-Risk Customers",
         "Provide special offers and personalised campaigns to encourage repeat purchases."),
        ("03", "Reward Loyal Customers",
         "Introduce discounts and loyalty programmes for valuable customers."),
        ("04", "Improve Cross-Selling",
         "Use product recommendations to suggest complementary products."),
        ("05", "Target High-Revenue Countries",
         "Focus marketing campaigns on countries generating higher revenue."),
        ("06", "Analyse Monthly Sales Trends",
         "Use monthly revenue patterns to improve business planning and inventory decisions.")
    ]

    for number, title, description in recommendations:

        st.markdown(f"""
            <div style="
                background: #171E2B;
                padding: 17px 20px;
                border-radius: 12px;
                border: 1px solid #29364A;
                margin-bottom: 12px;
                display: flex;
                gap: 15px;
                align-items: flex-start;
            ">
                <div style="
                    background: #1D4ED8;
                    color: #FFFFFF;
                    padding: 9px 12px;
                    border-radius: 8px;
                    font-weight: 700;
                ">{number}</div>
                <div>
                    <h4 style="
                        color: #00D9FF;
                        margin: 0 0 6px 0;
                    ">{title}</h4>
                    <p style="
                        color: #CBD5E1;
                        margin: 0;
                    ">{description}</p>
                </div>
            </div>
        """, unsafe_allow_html=True)

# --------------------------------------------------


# DOWNLOAD REPORTS PAGE
# --------------------------------------------------

elif page == "Download Reports":

    st.markdown("""
        <div style="
            background: linear-gradient(120deg, #101B35, #123B70);
            padding: 28px;
            border-radius: 16px;
            margin-bottom: 25px;
            border: 1px solid #2563EB;
        ">
            <h1 style="color: #FFFFFF; margin: 0;">
                📥 Download Reports
            </h1>
            <p style="color: #CBD5E1; margin: 8px 0 0 0;">
                Download your business datasets and machine learning reports.
            </p>
        </div>
    """, unsafe_allow_html=True)

    st.markdown("### 📂 Available Project Reports")

    st.info(
        "Choose a report below to download the corresponding dataset "
        "in CSV format."
    )

    report_col1, report_col2, report_col3 = st.columns(3)

    with report_col1:

        st.markdown("""
            <div style="
                background: #171E2B;
                padding: 22px;
                border-radius: 14px;
                border: 1px solid #29364A;
                border-top: 4px solid #00D9FF;
                min-height: 170px;
            ">
                <h2 style="color: #00D9FF;">📊</h2>
                <h3 style="color: #F8FAFC;">Sales Dataset</h3>
                <p style="color: #94A3B8;">
                    Complete sales transaction records.
                </p>
            </div>
        """, unsafe_allow_html=True)

        st.download_button(
            label="⬇ Download Sales Dataset",
            data=sales_df.to_csv(index=False).encode("utf-8"),
            file_name="final_business_dataset.csv",
            mime="text/csv",
            use_container_width=True
        )

    with report_col2:

        st.markdown("""
            <div style="
                background: #171E2B;
                padding: 22px;
                border-radius: 14px;
                border: 1px solid #29364A;
                border-top: 4px solid #60A5FA;
                min-height: 170px;
            ">
                <h2 style="color: #60A5FA;">👥</h2>
                <h3 style="color: #F8FAFC;">Customer Segments</h3>
                <p style="color: #94A3B8;">
                    Customer segmentation and clustering results.
                </p>
            </div>
        """, unsafe_allow_html=True)

        st.download_button(
            label="⬇ Download Customer Segments",
            data=customer_df.to_csv(index=False).encode("utf-8"),
            file_name="customer_segments.csv",
            mime="text/csv",
            use_container_width=True
        )

    with report_col3:

        st.markdown("""
            <div style="
                background: #171E2B;
                padding: 22px;
                border-radius: 14px;
                border: 1px solid #29364A;
                border-top: 4px solid #34D399;
                min-height: 170px;
            ">
                <h2 style="color: #34D399;">🛍️</h2>
                <h3 style="color: #F8FAFC;">Product Recommendations</h3>
                <p style="color: #94A3B8;">
                    Apriori product association rule results.
                </p>
            </div>
        """, unsafe_allow_html=True)

        st.download_button(
            label="⬇ Download Recommendations",
            data=recommendation_df.to_csv(index=False).encode("utf-8"),
            file_name="product_recommendations.csv",
            mime="text/csv",
            use_container_width=True
        )

    st.markdown("---")

    st.markdown("### 📋 Report Summary")

    summary_col1, summary_col2, summary_col3 = st.columns(3)

    summary = [
        (summary_col1, "SALES RECORDS", f"{len(sales_df):,}"),
        (summary_col2, "CUSTOMER RECORDS", f"{len(customer_df):,}"),
        (summary_col3, "RECOMMENDATION RULES", f"{len(recommendation_df):,}")
    ]

    for column, label, value in summary:
        with column:
            st.markdown(f"""
                <div style="
                    background: #171E2B;
                    padding: 18px;
                    border-radius: 12px;
                    border: 1px solid #29364A;
                ">
                    <p style="
                        color: #94A3B8;
                        font-size: 11px;
                        font-weight: 700;
                    ">{label}</p>
                    <h2 style="color: #00D9FF; margin: 0;">
                        {value}
                    </h2>
                </div>
            """, unsafe_allow_html=True)

# --------------------------------------------------

# FOOTER
# --------------------------------------------------

st.markdown("---")

st.markdown("""
<div style="
    text-align: center;
    color: #123B66;
    font-weight: bold;
    padding: 10px;
">
    Business Recommendation System | Machine Learning Project
</div>
""", unsafe_allow_html=True)
