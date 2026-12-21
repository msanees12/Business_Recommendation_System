import streamlit as st
import pandas as pd
from pathlib import Path
import hashlib
import hmac

from supabase import create_client


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Data to Decision - Business Recommendation System",
    page_icon="📊",
    layout="wide"
)

APP_TITLE = "Data to Decision - Business Recommendation System"


# ==========================================
# BLUE AND WHITE THEME
# ==========================================

st.markdown("""
<style>
.stApp {
    background-color: #F5F8FC;
    color: #183153;
}

h1, h2, h3, h4, h5, h6 {
    color: #123B66 !important;
}

[data-testid="stSidebar"] {
    background-color: #E8F1FB;
}

[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #D5E2F0;
    padding: 18px;
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(18,59,102,0.05);
}

.stButton > button,
.stDownloadButton > button,
.stFormSubmitButton > button {
    background: #1769AA;
    color: white !important;
    border: 1px solid #1769AA;
    border-radius: 8px;
    font-weight: 600;
}

.stButton > button:hover,
.stDownloadButton > button:hover,
.stFormSubmitButton > button:hover {
    background: #0F4C81;
    border-color: #0F4C81;
}

input, textarea {
    background-color: #FFFFFF !important;
    color: #183153 !important;
}

[data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    color: #183153 !important;
}

[data-testid="stAlert"] {
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# SUPABASE CONNECTION
# ==========================================

def get_public_client():
    return create_client(
        st.secrets["supabase"]["url"],
        st.secrets["supabase"]["publishable_key"]
    )


def get_admin_client():
    return create_client(
        st.secrets["supabase"]["url"],
        st.secrets["supabase"]["secret_key"]
    )


# ==========================================
# ADMIN PASSWORD AUTHENTICATION
# ==========================================

def verify_password(password, salt_hex, expected_hash):
    try:
        calculated_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            310000
        ).hex()

        return hmac.compare_digest(
            calculated_hash,
            expected_hash
        )

    except (ValueError, TypeError):
        return False


def authenticate_admin(username, password):
    try:
        account = st.secrets["auth"]["admin"]

        return (
            username == account["username"]
            and verify_password(
                password,
                account["salt"],
                account["password_hash"]
            )
        )

    except (KeyError, TypeError):
        return False


# ==========================================
# SESSION STATE
# ==========================================

defaults = {
    "authenticated": False,
    "username": "",
    "role": "",
    "user_id": "",
    "full_name": "",
    "email": "",
    "approval_message": ""
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def logout():
    for key, value in defaults.items():
        st.session_state[key] = value

    st.rerun()


# ==========================================
# GET USER PROFILE
# ==========================================

def get_user_profile(user_id):
    client = get_admin_client()

    result = (
        client.table("user_profiles")
        .select("*")
        .eq("id", user_id)
        .execute()
    )

    if result.data:
        return result.data[0]

    return None


# ==========================================
# APPROVAL SUCCESS POPUP
# ==========================================

@st.dialog("User Management")
def approval_popup():
    st.success(st.session_state.approval_message)

    if st.button("OK", use_container_width=True):
        st.session_state.approval_message = ""
        st.rerun()


# ==========================================
# LOGIN AND REGISTRATION PAGE
# ==========================================

if not st.session_state.authenticated:

    st.markdown(
        f"""
        <h1 style="text-align:center;color:#123B66;">
        {APP_TITLE}
        </h1>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        """
        <p style="text-align:center;color:#52677F;">
        Machine Learning Based Business Recommendation System
        </p>
        """,
        unsafe_allow_html=True
    )

    left, center, right = st.columns([1, 1.5, 1])

    with center:

        with st.container(border=True):

            login_tab, register_tab = st.tabs([
                "Sign In",
                "Create Account"
            ])

            # ------------------------------
            # SIGN IN
            # ------------------------------

            with login_tab:

                st.subheader("Welcome Back")

                with st.form("login_form"):

                    login_username = st.text_input(
                        "Username"
                    )

                    login_password = st.text_input(
                        "Password",
                        type="password"
                    )

                    submitted = st.form_submit_button(
                        "Sign In",
                        use_container_width=True
                    )

                if submitted:

                    username = login_username.strip()

                    if not username or not login_password:

                        st.warning(
                            "Enter your username and password."
                        )

                    elif authenticate_admin(
                        username,
                        login_password
                    ):

                        st.session_state.authenticated = True
                        st.session_state.username = username
                        st.session_state.full_name = "Administrator"
                        st.session_state.role = "admin"

                        st.rerun()

                    else:

                        try:
                            admin_client = get_admin_client()

                            result = (
                                admin_client.table("user_profiles")
                                .select("*")
                                .eq("username", username)
                                .execute()
                            )

                            if not result.data:

                                st.error(
                                    "Incorrect username or password."
                                )

                            else:

                                profile = result.data[0]

                                client = get_public_client()

                                response = (
                                    client.auth.sign_in_with_password({
                                        "email": profile["email"],
                                        "password": login_password
                                    })
                                )

                                if response.user is None:

                                    st.error("Login failed.")

                                elif str(response.user.id) != str(profile["id"]):

                                    st.error("Login failed.")

                                elif profile["status"] == "pending":

                                    st.warning(
                                        "Your account is pending "
                                        "admin approval."
                                    )

                                elif profile["status"] == "rejected":

                                    st.error(
                                        "Your account has been rejected. "
                                        "Contact the administrator."
                                    )

                                elif profile["status"] == "approved":

                                    st.session_state.authenticated = True
                                    st.session_state.username = username
                                    st.session_state.full_name = profile["full_name"]
                                    st.session_state.email = profile["email"]
                                    st.session_state.user_id = str(profile["id"])
                                    st.session_state.role = "user"

                                    st.rerun()

                        except Exception:

                            st.error(
                                "Login failed. Check your credentials "
                                "and confirm your email address."
                            )

            # ------------------------------
            # CREATE ACCOUNT
            # ------------------------------

            with register_tab:

                st.subheader("Create New Account")

                with st.form("register_form"):

                    full_name = st.text_input("Full Name")

                    new_username = st.text_input("Choose Username")

                    email = st.text_input("Email Address")

                    password = st.text_input(
                        "Password",
                        type="password"
                    )

                    confirm_password = st.text_input(
                        "Confirm Password",
                        type="password"
                    )

                    register = st.form_submit_button(
                        "Create Account",
                        use_container_width=True
                    )

                if register:

                    if not all([
                        full_name.strip(),
                        new_username.strip(),
                        email.strip(),
                        password,
                        confirm_password
                    ]):

                        st.warning("Please fill in all fields.")

                    elif len(password) < 8:

                        st.warning(
                            "Password must contain at least 8 characters."
                        )

                    elif password != confirm_password:

                        st.error("Passwords do not match.")

                    else:

                        try:
                            client = get_public_client()

                            response = client.auth.sign_up({
                                "email": email.strip().lower(),
                                "password": password,
                                "options": {
                                    "data": {
                                        "full_name": full_name.strip(),
                                        "username": new_username.strip()
                                    }
                                }
                            })

                            if response.user:

                                st.success(
                                    "Account registration submitted!"
                                )

                                st.info(
                                    "Confirm your email if required, "
                                    "then wait for admin approval."
                                )

                            else:

                                st.error(
                                    "Registration could not be completed."
                                )

                        except Exception:

                            st.error(
                                "Registration failed. Check whether "
                                "your email or username is already "
                                "registered."
                            )

    st.stop()


# ==========================================
# CHECK APPROVED USER STATUS
# ==========================================

if st.session_state.role == "user":

    try:
        profile = get_user_profile(
            st.session_state.user_id
        )

        if not profile or profile["status"] != "approved":

            st.error(
                "Your account is not approved for dashboard access."
            )

            if st.button("Return to Login"):
                logout()

            st.stop()

    except Exception:

        st.error("Unable to verify account status.")

        if st.button("Return to Login"):
            logout()

        st.stop()


# ==========================================
# DATASET PATHS
# ==========================================

BASE_DIR = Path(__file__).parent
DATASET_DIR = BASE_DIR / "dataset"

SALES_PATH = DATASET_DIR / "final_business_dataset.csv"
CUSTOMER_PATH = DATASET_DIR / "customer_segments.csv"
RECOMMENDATION_PATH = DATASET_DIR / "product_recommendations.csv"


# ==========================================
# LOAD DATASETS
# ==========================================

@st.cache_data
def load_data():

    sales_df = pd.read_csv(
        SALES_PATH,
        parse_dates=["InvoiceDate"]
    )

    customer_df = pd.read_csv(CUSTOMER_PATH)

    recommendation_df = pd.read_csv(RECOMMENDATION_PATH)

    if "YearMonth" not in sales_df.columns:

        sales_df["YearMonth"] = (
            sales_df["InvoiceDate"]
            .dt.to_period("M")
            .astype(str)
        )

    return sales_df, customer_df, recommendation_df


# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

st.sidebar.title("📊 Business Dashboard")

st.sidebar.write(
    f"**Signed in:** {st.session_state.username}"
)

st.sidebar.caption(
    f"Role: {st.session_state.role.title()}"
)

if st.sidebar.button(
    "Log Out",
    use_container_width=True
):
    logout()

st.sidebar.markdown("---")

pages = [
    "Home",
    "Data Analysis",
    "Visualizations",
    "Customer Segmentation",
    "Product Recommendations",
    "Business Insights",
    "Download Reports",
    "Real-Time Data Analyzer"
]

if st.session_state.role == "admin":

    pages.append("Admin User Management")

page = st.sidebar.radio(
    "Navigation",
    pages
)

st.sidebar.markdown("---")

st.sidebar.info(
    "Machine Learning Based Business Recommendation System"
)


# ==========================================
# ADMIN USER MANAGEMENT
# ==========================================

if page == "Admin User Management":

    st.title("👤 Admin User Management")

    st.write(
        "Review registrations and manage user access."
    )

    if st.session_state.approval_message:
        approval_popup()

    try:
        admin_client = get_admin_client()

        result = (
            admin_client.table("user_profiles")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )

        users = result.data or []

        pending = [
            u for u in users
            if u["status"] == "pending"
        ]

        approved = [
            u for u in users
            if u["status"] == "approved"
        ]

        rejected = [
            u for u in users
            if u["status"] == "rejected"
        ]

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Total Users", len(users))
        c2.metric("Pending", len(pending))
        c3.metric("Approved", len(approved))
        c4.metric("Rejected", len(rejected))

        st.markdown("---")

        pending_tab, approved_tab, rejected_tab = st.tabs([
            "Pending Requests",
            "Approved Users",
            "Rejected Users"
        ])

        # ------------------------------
        # PENDING REQUESTS
        # ------------------------------

        with pending_tab:

            if not pending:

                st.info("No pending registration requests.")

            for user in pending:

                with st.container(border=True):

                    st.subheader(user["full_name"])

                    st.write(
                        "**Username:**",
                        user["username"]
                    )

                    st.write(
                        "**Email:**",
                        user["email"]
                    )

                    st.write(
                        "**Registered:**",
                        user.get("created_at", "")
                    )

                    st.warning("Status: Pending Approval")

                    c1, c2 = st.columns(2)

                    if c1.button(
                        "Approve",
                        key=f"approve_{user['id']}",
                        use_container_width=True
                    ):

                        try:
                            (
                                admin_client.table("user_profiles")
                                .update({"status": "approved"})
                                .eq("id", user["id"])
                                .eq("status", "pending")
                                .execute()
                            )

                            st.session_state.approval_message = (
                                f"{user['full_name']} has been approved "
                                "successfully."
                            )

                            st.rerun()

                        except Exception:

                            st.error("Unable to approve user.")

                    if c2.button(
                        "Reject",
                        key=f"reject_{user['id']}",
                        use_container_width=True
                    ):

                        try:
                            (
                                admin_client.table("user_profiles")
                                .update({"status": "rejected"})
                                .eq("id", user["id"])
                                .eq("status", "pending")
                                .execute()
                            )

                            st.session_state.approval_message = (
                                f"{user['full_name']}'s request "
                                "has been rejected."
                            )

                            st.rerun()

                        except Exception:

                            st.error("Unable to reject user.")

        # ------------------------------
        # APPROVED USERS
        # ------------------------------

        with approved_tab:

            if not approved:

                st.info("No approved users.")

            for user in approved:

                with st.container(border=True):

                    st.subheader(user["full_name"])

                    st.write(
                        "**Username:**",
                        user["username"]
                    )

                    st.write(
                        "**Email:**",
                        user["email"]
                    )

                    st.success("Approved")

        # ------------------------------
        # REJECTED USERS
        # ------------------------------

        with rejected_tab:

            if not rejected:

                st.info("No rejected users.")

            for user in rejected:

                with st.container(border=True):

                    st.subheader(user["full_name"])

                    st.write(
                        "**Username:**",
                        user["username"]
                    )

                    st.write(
                        "**Email:**",
                        user["email"]
                    )

                    st.error("Rejected")

    except Exception:

        st.error(
            "Unable to load user requests. "
            "Check the Supabase connection and secrets."
        )

    st.stop()


# ==========================================
# LOAD PROJECT DATA
# ==========================================

try:

    sales_df, customer_df, recommendation_df = load_data()

except Exception as e:

    st.error("Unable to load project datasets.")
    st.code(str(e))
    st.stop()


# ==========================================
# HOME PAGE
# ==========================================

if page == "Home":

    st.title(f"📊 {APP_TITLE}")

    st.subheader(
        "From Data to Decisions: The Power of Machine Learning "
        "in Business Recommendations"
    )

    st.markdown("""
    <div style="
        background-color:#BDE6F5;
        color:#123B66;
        padding:18px;
        border-radius:10px;
        border:2px solid #6CB6D8;
        font-weight:bold;
        text-align:center;
        font-size:18px;
    ">
        Your Business Recommendation System is ready!
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    total_revenue = sales_df["Revenue"].sum()
    total_orders = sales_df["InvoiceNo"].nunique()
    total_customers = sales_df["CustomerID"].nunique()
    total_products = sales_df["Description"].nunique()
    total_countries = sales_df["Country"].nunique()

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Revenue", f"£{total_revenue:,.2f}")
    c2.metric("Total Orders", f"{total_orders:,}")
    c3.metric("Total Customers", f"{total_customers:,}")

    c4, c5, c6 = st.columns(3)

    c4.metric("Unique Products", f"{total_products:,}")
    c5.metric("Countries", f"{total_countries:,}")
    c6.metric("Recommendation Rules", f"{len(recommendation_df):,}")

    st.markdown("---")

    st.subheader("Project Modules")

    st.write("""
    1. Data Analysis
    2. Sales Visualizations
    3. Customer Segmentation using K-Means
    4. Product Recommendations using Apriori
    5. Business Insights
    6. Download Reports
    7. Real-Time Data Analyzer
    """)


# ==========================================
# DATA ANALYSIS
# ==========================================

elif page == "Data Analysis":

    st.title("📊 Data Analysis")

    countries = sorted(
        set(sales_df["Country"].dropna().unique()) | {"India"}
    )

    selected_country = st.selectbox(
        "Select Country",
        ["All Countries"] + countries
    )

    if selected_country == "All Countries":

        filtered_df = sales_df

    else:

        filtered_df = sales_df[
            sales_df["Country"] == selected_country
        ]

    if filtered_df.empty:

        st.warning(
            f"No sales records are available for {selected_country}."
        )

    else:

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Total Revenue",
            f"£{filtered_df['Revenue'].sum():,.2f}"
        )

        c2.metric(
            "Total Orders",
            filtered_df["InvoiceNo"].nunique()
        )

        c3.metric(
            "Unique Products",
            filtered_df["Description"].nunique()
        )

        st.markdown("---")

        st.subheader("Sales Dataset Preview")

        st.dataframe(
            filtered_df.head(20),
            use_container_width=True
        )

        st.write(
            "Total Records:",
            f"{len(filtered_df):,}"
        )

        st.write(
            "Total Columns:",
            len(filtered_df.columns)
        )

        st.write(
            "Available Columns:",
            ", ".join(filtered_df.columns)
        )


# ==========================================
# VISUALIZATIONS
# ==========================================

elif page == "Visualizations":

    st.title("📈 Sales Visualizations")

    st.subheader("Monthly Revenue Analysis")

    monthly_revenue = (
        sales_df.groupby("YearMonth")["Revenue"]
        .sum()
        .sort_index()
    )

    st.line_chart(monthly_revenue)

    st.markdown("---")

    st.subheader("Top 10 Best-Selling Products")

    top_products = (
        sales_df.groupby("Description")["Quantity"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
    )

    st.bar_chart(top_products)

    st.markdown("---")

    st.subheader("Top 10 Countries by Revenue")

    top_countries = (
        sales_df.groupby("Country")["Revenue"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
    )

    st.bar_chart(top_countries)


# ==========================================
# CUSTOMER SEGMENTATION
# ==========================================

elif page == "Customer Segmentation":

    st.title("👥 Customer Segmentation")

    st.write(
        "Customers are grouped using K-Means clustering."
    )

    if "Customer_Segment" not in customer_df.columns:

        st.error("Customer_Segment column is missing.")

    else:

        segment_counts = (
            customer_df["Customer_Segment"]
            .value_counts()
        )

        st.subheader("Customer Segment Distribution")

        st.bar_chart(segment_counts)

        st.markdown("---")

        st.subheader("Customer Segment Details")

        for segment, count in segment_counts.items():

            percentage = count / len(customer_df) * 100

            st.write(
                f"**{segment}:** {count:,} customers "
                f"({percentage:.2f}%)"
            )

        st.markdown("---")

        st.subheader("Customer Segmentation Dataset")

        st.dataframe(
            customer_df,
            use_container_width=True
        )


# ==========================================
# PRODUCT RECOMMENDATIONS
# ==========================================

elif page == "Product Recommendations":

    st.title("🛍️ Product Recommendations")

    st.write(
        "Find products frequently purchased together "
        "using the Apriori algorithm."
    )

    required_columns = [
        "Product",
        "Recommended_Product",
        "confidence",
        "lift"
    ]

    if not all(
        c in recommendation_df.columns
        for c in required_columns
    ):

        st.error("Required recommendation columns are missing.")

    else:

        product_list = sorted(
            recommendation_df["Product"]
            .dropna()
            .unique()
            .tolist()
        )

        selected_product = st.selectbox(
            "Select a Product",
            product_list
        )

        if st.button("Get Recommendations"):

            results = recommendation_df[
                recommendation_df["Product"] == selected_product
            ].copy()

            results = (
                results.sort_values(
                    ["confidence", "lift"],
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
                    display_results["lift"].round(2)
                )

                display_results.columns = [
                    "Recommended Product",
                    "Confidence (%)",
                    "Lift"
                ]

                st.dataframe(
                    display_results,
                    use_container_width=True
                )


# ==========================================
# BUSINESS INSIGHTS
# ==========================================

elif page == "Business Insights":

    st.title("💡 Business Insights")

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

    c1, c2 = st.columns(2)

    c1.metric(
        "Total Revenue",
        f"£{total_revenue:,.2f}"
    )

    c2.metric(
        "Average Order Value",
        f"£{average_order_value:,.2f}"
    )

    st.markdown("---")

    st.subheader("Important Business Findings")

    st.write("🏆 **Top-Selling Product:**", top_product)

    st.write("🌍 **Highest Revenue Country:**", top_country)

    st.write("📅 **Best Revenue Month:**", best_month)

    st.markdown("---")

    st.subheader("Business Recommendations")

    st.write("""
    1. Focus on promoting best-selling products.
    2. Provide special offers to at-risk customers.
    3. Reward loyal customers.
    4. Increase cross-selling through recommendations.
    5. Focus marketing on high-revenue countries.
    6. Analyse monthly sales trends.
    """)


# ==========================================
# DOWNLOAD REPORTS
# ==========================================

elif page == "Download Reports":

    st.title("📥 Download Reports")

    st.write("Download project datasets as CSV reports.")

    st.subheader("Sales Dataset")

    st.download_button(
        "Download Sales Dataset",
        sales_df.to_csv(index=False).encode("utf-8"),
        file_name="final_business_dataset.csv",
        mime="text/csv"
    )

    st.markdown("---")

    st.subheader("Customer Segmentation Report")

    st.download_button(
        "Download Customer Segments",
        customer_df.to_csv(index=False).encode("utf-8"),
        file_name="customer_segments.csv",
        mime="text/csv"
    )

    st.markdown("---")

    st.subheader("Product Recommendation Report")

    st.download_button(
        "Download Product Recommendations",
        recommendation_df.to_csv(index=False).encode("utf-8"),
        file_name="product_recommendations.csv",
        mime="text/csv"
    )


# ==========================================
# REAL-TIME DATA ANALYZER
# ==========================================

elif page == "Real-Time Data Analyzer":

    st.title("Real-Time Data Analyzer")

    st.write(
        "Upload a business dataset or enter records "
        "manually for instant analysis."
    )

    st.info(
        "This page does not overwrite the original project datasets."
    )

    input_method = st.radio(
        "Choose Input Method",
        [
            "Upload CSV / Excel file",
            "Enter data manually"
        ],
        horizontal=True
    )

    realtime_df = None

    if input_method == "Upload CSV / Excel file":

        uploaded_file = st.file_uploader(
            "Upload Business Dataset",
            type=["csv", "xlsx"]
        )

        if uploaded_file is not None:

            try:

                if uploaded_file.name.lower().endswith(".csv"):

                    realtime_df = pd.read_csv(uploaded_file)

                else:

                    realtime_df = pd.read_excel(uploaded_file)

                st.success("File uploaded successfully.")

            except Exception:

                st.error("Unable to read the uploaded file.")

    else:

        st.subheader("Enter Business Records")

        manual_rows = st.number_input(
            "Number of Records",
            min_value=1,
            max_value=100,
            value=1,
            step=1
        )

        with st.form("manual_data_form"):

            records = []

            for i in range(int(manual_rows)):

                st.markdown(f"**Record {i + 1}**")

                c1, c2, c3 = st.columns(3)

                invoice = c1.text_input(
                    "Invoice Number",
                    value=f"INV-{i + 1}",
                    key=f"invoice_{i}"
                )

                product = c2.text_input(
                    "Product Name",
                    value="Product A",
                    key=f"product_{i}"
                )

                quantity = c3.number_input(
                    "Quantity",
                    min_value=1,
                    value=1,
                    key=f"quantity_{i}"
                )

                c4, c5, c6 = st.columns(3)

                price = c4.number_input(
                    "Unit Price",
                    min_value=0.0,
                    value=10.0,
                    key=f"price_{i}"
                )

                customer = c5.text_input(
                    "Customer ID",
                    value=f"CUST-{i + 1}",
                    key=f"customer_{i}"
                )

                country = c6.text_input(
                    "Country",
                    value="India",
                    key=f"country_{i}"
                )

                date = st.date_input(
                    "Invoice Date",
                    key=f"date_{i}"
                )

                records.append({
                    "InvoiceNo": invoice,
                    "Description": product,
                    "Quantity": quantity,
                    "UnitPrice": price,
                    "CustomerID": customer,
                    "Country": country,
                    "InvoiceDate": date
                })

            submitted = st.form_submit_button(
                "Analyze Manual Data",
                use_container_width=True
            )

        if submitted:

            realtime_df = pd.DataFrame(records)

    if realtime_df is not None:

        if realtime_df.empty:

            st.warning("The dataset has no records.")

        else:

            analysis_df = realtime_df.copy()

            aliases = {
                "invoice": "InvoiceNo",
                "invoice_no": "InvoiceNo",
                "invoiceno": "InvoiceNo",
                "order_id": "InvoiceNo",
                "product": "Description",
                "product_name": "Description",
                "item": "Description",
                "description": "Description",
                "customer": "CustomerID",
                "customer_id": "CustomerID",
                "customerid": "CustomerID",
                "price": "UnitPrice",
                "unit_price": "UnitPrice",
                "unitprice": "UnitPrice",
                "quantity": "Quantity",
                "date": "InvoiceDate",
                "invoice_date": "InvoiceDate",
                "country": "Country",
                "revenue": "Revenue"
            }

            rename_map = {}

            for column in analysis_df.columns:

                normalized = (
                    str(column).strip().lower()
                    .replace(" ", "_")
                    .replace("-", "_")
                )

                if normalized in aliases:

                    rename_map[column] = aliases[normalized]

            analysis_df = analysis_df.rename(columns=rename_map)

            for column in ["Quantity", "UnitPrice", "Revenue"]:

                if column in analysis_df.columns:

                    analysis_df[column] = pd.to_numeric(
                        analysis_df[column],
                        errors="coerce"
                    )

            if (
                "Revenue" not in analysis_df.columns
                and {"Quantity", "UnitPrice"}.issubset(
                    analysis_df.columns
                )
            ):

                analysis_df["Revenue"] = (
                    analysis_df["Quantity"]
                    * analysis_df["UnitPrice"]
                )

            st.subheader("Data Preview")

            st.dataframe(
                analysis_df.head(20),
                use_container_width=True
            )

            st.subheader("Instant Business Analysis")

            c1, c2, c3, c4 = st.columns(4)

            c1.metric("Records", len(analysis_df))

            if "Revenue" in analysis_df.columns:

                c2.metric(
                    "Total Revenue",
                    f"{analysis_df['Revenue'].sum():,.2f}"
                )

            else:

                c2.metric("Total Revenue", "N/A")

            if "InvoiceNo" in analysis_df.columns:

                c3.metric(
                    "Unique Orders",
                    analysis_df["InvoiceNo"].nunique()
                )

            else:

                c3.metric("Unique Orders", "N/A")

            if "CustomerID" in analysis_df.columns:

                c4.metric(
                    "Unique Customers",
                    analysis_df["CustomerID"].nunique()
                )

            else:

                c4.metric("Unique Customers", "N/A")

            if {"Description", "Quantity"}.issubset(
                analysis_df.columns
            ):

                st.subheader("Top Products")

                top_products = (
                    analysis_df.groupby("Description")["Quantity"]
                    .sum()
                    .sort_values(ascending=False)
                    .head(10)
                )

                st.bar_chart(top_products)

            st.markdown("---")

            st.subheader("Machine Learning Evaluation")

            # ------------------------------
            # K-MEANS
            # ------------------------------

            st.markdown("**1. K-Means Clustering**")

            numeric_columns = analysis_df.select_dtypes(
                include="number"
            ).columns.tolist()

            if len(analysis_df) >= 3 and len(numeric_columns) >= 2:

                try:

                    from sklearn.cluster import KMeans
                    from sklearn.preprocessing import StandardScaler
                    from sklearn.impute import SimpleImputer
                    from sklearn.metrics import silhouette_score

                    features = analysis_df[numeric_columns].copy()

                    features = features.replace(
                        [float("inf"), float("-inf")],
                        float("nan")
                    )

                    features = features.dropna(
                        axis=1,
                        how="all"
                    )

                    if features.shape[1] >= 2:

                        features = SimpleImputer(
                            strategy="median"
                        ).fit_transform(features)

                        features = StandardScaler().fit_transform(
                            features
                        )

                        cluster_count = min(
                            3,
                            len(features) - 1
                        )

                        labels = KMeans(
                            n_clusters=cluster_count,
                            random_state=42,
                            n_init=10
                        ).fit_predict(features)

                        st.write(
                            f"Clusters created: {cluster_count}"
                        )

                        if 1 < len(set(labels)) < len(labels):

                            score = silhouette_score(
                                features,
                                labels,
                                sample_size=min(
                                    len(labels),
                                    2000
                                ),
                                random_state=42
                            )

                            st.metric(
                                "Silhouette Score",
                                f"{score:.3f}"
                            )

                        st.dataframe(
                            pd.Series(
                                labels,
                                name="Cluster"
                            )
                            .value_counts()
                            .sort_index()
                            .rename_axis("Cluster")
                            .reset_index(name="Records"),
                            use_container_width=True
                        )

                    else:

                        st.info(
                            "At least two usable numeric "
                            "columns are required."
                        )

                except Exception:

                    st.warning(
                        "K-Means could not be calculated."
                    )

            else:

                st.info(
                    "K-Means requires at least 3 rows "
                    "and 2 numeric columns."
                )

            # ------------------------------
            # RANDOM FOREST
            # ------------------------------

            st.markdown("**2. Random Forest Classification**")

            target_candidates = [
                c for c in analysis_df.columns
                if 2 <= analysis_df[c].nunique(dropna=True)
                <= max(20, int(len(analysis_df) * 0.5))
            ]

            if target_candidates and len(analysis_df) >= 10:

                target = st.selectbox(
                    "Choose Target Column",
                    target_candidates,
                    key="rf_target"
                )

                if st.button("Evaluate Random Forest"):

                    try:

                        from sklearn.ensemble import RandomForestClassifier
                        from sklearn.model_selection import train_test_split
                        from sklearn.preprocessing import LabelEncoder
                        from sklearn.impute import SimpleImputer
                        from sklearn.metrics import (
                            accuracy_score,
                            precision_score,
                            recall_score,
                            f1_score
                        )

                        rf_data = analysis_df.dropna(
                            subset=[target]
                        ).copy()

                        y = rf_data[target].astype(str)

                        X = rf_data.drop(
                            columns=[target]
                        ).select_dtypes(include="number")

                        X = X.replace(
                            [float("inf"), float("-inf")],
                            float("nan")
                        )

                        X = X.dropna(
                            axis=1,
                            how="all"
                        )

                        if X.empty:

                            st.warning(
                                "Numeric feature columns are required."
                            )

                        elif (
                            y.nunique() < 2
                            or y.value_counts().min() < 2
                        ):

                            st.warning(
                                "Each target class needs at least "
                                "two records."
                            )

                        else:

                            encoder = LabelEncoder()

                            y_encoded = encoder.fit_transform(y)

                            X_train, X_test, y_train, y_test = (
                                train_test_split(
                                    X,
                                    y_encoded,
                                    test_size=0.25,
                                    random_state=42,
                                    stratify=y_encoded
                                )
                            )

                            imputer = SimpleImputer(
                                strategy="median"
                            )

                            X_train = imputer.fit_transform(X_train)
                            X_test = imputer.transform(X_test)

                            model = RandomForestClassifier(
                                n_estimators=100,
                                random_state=42,
                                class_weight="balanced"
                            )

                            model.fit(X_train, y_train)

                            predictions = model.predict(X_test)

                            m1, m2, m3, m4 = st.columns(4)

                            m1.metric(
                                "Accuracy",
                                f"{accuracy_score(y_test, predictions)*100:.2f}%"
                            )

                            m2.metric(
                                "Precision",
                                f"{precision_score(y_test, predictions, average='weighted', zero_division=0)*100:.2f}%"
                            )

                            m3.metric(
                                "Recall",
                                f"{recall_score(y_test, predictions, average='weighted', zero_division=0)*100:.2f}%"
                            )

                            m4.metric(
                                "F1 Score",
                                f"{f1_score(y_test, predictions, average='weighted', zero_division=0)*100:.2f}%"
                            )

                            st.caption(
                                "Evaluation metrics are calculated "
                                "on held-out test data."
                            )

                    except Exception:

                        st.warning(
                            "Random Forest could not be evaluated. "
                            "Check the target classes and dataset size."
                        )

            else:

                st.info(
                    "Random Forest requires at least 10 rows "
                    "and a suitable classification target."
                )

            # ------------------------------
            # APRIORI
            # ------------------------------

            st.markdown("**3. Apriori Association Rules**")

            if {"InvoiceNo", "Description"}.issubset(
                analysis_df.columns
            ):

                if st.button("Generate Apriori Recommendations"):

                    try:

                        from mlxtend.frequent_patterns import (
                            apriori,
                            association_rules
                        )

                        basket = analysis_df.dropna(
                            subset=["InvoiceNo", "Description"]
                        )

                        basket = (
                            basket.groupby(
                                ["InvoiceNo", "Description"]
                            )
                            .size()
                            .unstack(fill_value=0)
                            .gt(0)
                        )

                        if (
                            basket.shape[0] < 2
                            or basket.shape[1] < 2
                        ):

                            st.warning(
                                "Multiple orders and products are required."
                            )

                        else:

                            frequent = apriori(
                                basket,
                                min_support=0.01,
                                use_colnames=True
                            )

                            if frequent.empty:

                                st.info(
                                    "No frequent itemsets found."
                                )

                            else:

                                rules = association_rules(
                                    frequent,
                                    metric="confidence",
                                    min_threshold=0.1
                                )

                                if rules.empty:

                                    st.info(
                                        "No association rules found."
                                    )

                                else:

                                    rules = rules.sort_values(
                                        ["confidence", "lift"],
                                        ascending=False
                                    ).head(10).copy()

                                    rules["antecedents"] = (
                                        rules["antecedents"]
                                        .apply(
                                            lambda x: ", ".join(
                                                map(str, x)
                                            )
                                        )
                                    )

                                    rules["consequents"] = (
                                        rules["consequents"]
                                        .apply(
                                            lambda x: ", ".join(
                                                map(str, x)
                                            )
                                        )
                                    )

                                    st.dataframe(
                                        rules[
                                            [
                                                "antecedents",
                                                "consequents",
                                                "support",
                                                "confidence",
                                                "lift"
                                            ]
                                        ],
                                        use_container_width=True
                                    )

                                    st.caption(
                                        "Apriori uses support, "
                                        "confidence and lift."
                                    )

                    except Exception:

                        st.warning(
                            "Apriori could not be run "
                            "on this dataset."
                        )

            else:

                st.info(
                    "InvoiceNo and Description columns "
                    "are required for Apriori."
                )

            st.download_button(
                "Download Analyzed Data",
                analysis_df.to_csv(index=False).encode("utf-8"),
                file_name="realtime_analyzed_data.csv",
                mime="text/csv"
            )


# ==========================================
# FOOTER
# ==========================================

st.markdown("---")

st.markdown("""
<div style="
    text-align:center;
    color:#123B66;
    font-weight:bold;
    padding:10px;
">
    Data to Decision - Business Recommendation System
    | Machine Learning Project
</div>
""", unsafe_allow_html=True)