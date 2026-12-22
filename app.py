import streamlit as st
import pandas as pd
import numpy as np
from pathlib import Path
import hashlib
import hmac
import io
import zipfile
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
# DARK BLUE DASHBOARD THEME
# ==========================================

st.markdown("""
<style>
.stApp {
    background-color: #182536;
    color: #FFFFFF;
}

[data-testid="stSidebar"] {
    background-color: #101C2B;
}

h1,h2,h3,h4,h5,h6 {
    color: #69B7FF !important;
}

p, label, [data-testid="stMarkdownContainer"] {
    color: #FFFFFF !important;
}

[data-testid="stMetric"] {
    background-color: #22344B;
    border: 1px solid #35465D;
    padding: 15px;
    border-radius: 12px;
}

[data-testid="stMetricValue"],
[data-testid="stMetricLabel"] {
    color: #FFFFFF !important;
}

.stButton > button,
.stDownloadButton > button,
.stFormSubmitButton > button {
    background-color: #1769AA;
    color: #FFFFFF !important;
    border-radius: 8px;
    font-weight: 600;
}

.stButton > button:hover,
.stDownloadButton > button:hover,
.stFormSubmitButton > button:hover {
    background-color: #0F4C81;
}

input, textarea {
    background-color: #22344B !important;
    color: #FFFFFF !important;
}

[data-baseweb="select"] > div {
    background-color: #22344B;
    color: #FFFFFF;
}

[data-testid="stForm"] {
    background-color: #22344B;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# SUPABASE CONNECTION
# ==========================================

def public_client():
    return create_client(
        st.secrets["supabase"]["url"],
        st.secrets["supabase"]["publishable_key"]
    )


def admin_client():
    return create_client(
        st.secrets["supabase"]["url"],
        st.secrets["supabase"]["secret_key"]
    )


def show_database_error(error):
    st.error("Supabase database operation failed.")
    st.write("Error Type:", type(error).__name__)

    if isinstance(error, KeyError):
        st.warning(
            "A required Streamlit secret or database column is missing."
        )

    code = getattr(error, "code", None)

    if code:
        st.write("Database Error Code:", code)

    message = getattr(error, "message", None)

    if message:
        st.write("Database Error:", message)
    else:
        st.write("Error Details:", str(error))


# ==========================================
# ADMIN AUTHENTICATION
# ==========================================

def authenticate_admin(username, password):
    try:
        a = st.secrets["auth"]["admin"]

        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            bytes.fromhex(a["salt"]),
            310000
        ).hex()

        return (
            username == a["username"]
            and hmac.compare_digest(
                digest,
                a["password_hash"]
            )
        )

    except (KeyError, ValueError, TypeError):
        return False


# ==========================================
# SESSION STATE
# ==========================================

DEFAULTS = dict(
    authenticated=False,
    username="",
    role="",
    user_id="",
    full_name="",
    email="",
    approval_message=""
)

for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v


def logout():
    for k in list(st.session_state.keys()):
        del st.session_state[k]

    st.rerun()


def profile_for(uid):
    result = (
        admin_client()
        .table("user_profiles")
        .select("*")
        .eq("id", uid)
        .execute()
    )

    return result.data[0] if result.data else None


# ==========================================
# APPROVAL POPUP
# ==========================================

@st.dialog("User Management")
def approval_popup():
    st.success(st.session_state.approval_message)

    if st.button("OK"):
        st.session_state.approval_message = ""
        st.rerun()


# ==========================================
# LOGIN AND REGISTRATION
# ==========================================

if not st.session_state.authenticated:

    st.title("📊 " + APP_TITLE)

    st.caption(
        "Machine Learning Based Business Recommendation System"
    )

    _, center, _ = st.columns([1, 1.5, 1])

    with center:

        with st.container(border=True):

            login, register = st.tabs([
                "Sign In",
                "Create Account"
            ])

            # ==================================
            # SIGN IN
            # ==================================

            with login:

                with st.form("login_form"):

                    username = st.text_input(
                        "Username"
                    ).strip()

                    password = st.text_input(
                        "Password",
                        type="password"
                    )

                    submit = st.form_submit_button(
                        "Sign In",
                        use_container_width=True
                    )

                if submit:

                    if not username or not password:

                        st.warning(
                            "Enter your username and password."
                        )

                    elif authenticate_admin(username, password):

                        st.session_state.update(
                            authenticated=True,
                            username=username,
                            role="admin",
                            full_name="Administrator"
                        )

                        st.rerun()

                    else:

                        try:
                            result = (
                                admin_client()
                                .table("user_profiles")
                                .select("*")
                                .eq("username", username)
                                .execute()
                            )

                            if not result.data:

                                st.error(
                                    "Incorrect username or password."
                                )

                            else:

                                p = result.data[0]

                                response = (
                                    public_client()
                                    .auth
                                    .sign_in_with_password({
                                        "email": p["email"],
                                        "password": password
                                    })
                                )

                                if (
                                    not response.user
                                    or str(response.user.id)
                                    != str(p["id"])
                                ):

                                    st.error("Login failed.")

                                elif p["status"] == "pending":

                                    st.warning(
                                        "Your account is pending "
                                        "admin approval."
                                    )

                                elif p["status"] == "rejected":

                                    st.error(
                                        "Your account has been rejected. "
                                        "Contact the administrator."
                                    )

                                elif p["status"] == "approved":

                                    st.session_state.update(
                                        authenticated=True,
                                        username=username,
                                        role="user",
                                        user_id=str(p["id"]),
                                        full_name=p.get(
                                            "full_name", username
                                        ),
                                        email=p["email"]
                                    )

                                    st.rerun()

                                else:

                                    st.error(
                                        "Account status is not approved."
                                    )

                        except Exception:

                            st.error(
                                "Login failed. Check your credentials "
                                "and email confirmation."
                            )

            # ==================================
            # CREATE ACCOUNT
            # ==================================

            with register:

                with st.form("register_form"):

                    name = st.text_input("Full Name")

                    username_new = st.text_input(
                        "Choose Username"
                    )

                    email = st.text_input(
                        "Email Address"
                    )

                    password_new = st.text_input(
                        "Password",
                        type="password"
                    )

                    confirm = st.text_input(
                        "Confirm Password",
                        type="password"
                    )

                    submit_reg = st.form_submit_button(
                        "Create Account",
                        use_container_width=True
                    )

                if submit_reg:

                    if not all([
                        name.strip(),
                        username_new.strip(),
                        email.strip(),
                        password_new,
                        confirm
                    ]):

                        st.warning(
                            "Please fill in all fields."
                        )

                    elif len(password_new) < 8:

                        st.warning(
                            "Password must contain at least 8 characters."
                        )

                    elif password_new != confirm:

                        st.error("Passwords do not match.")

                    else:

                        try:
                            response = (
                                public_client()
                                .auth
                                .sign_up({
                                    "email": email.strip().lower(),
                                    "password": password_new,
                                    "options": {
                                        "data": {
                                            "full_name": name.strip(),
                                            "username": username_new.strip()
                                        }
                                    }
                                })
                            )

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
                                "the email or username is already registered."
                            )

    st.stop()


# ==========================================
# VERIFY USER APPROVAL
# ==========================================

if st.session_state.role == "user":

    try:
        p = profile_for(st.session_state.user_id)

        if not p or p["status"] != "approved":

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
# SIDEBAR NAVIGATION
# ==========================================

st.sidebar.title("📊 Business Dashboard")

st.sidebar.write(
    "Signed in:",
    st.session_state.username
)

st.sidebar.caption(
    "Role: " + st.session_state.role.title()
)

if st.sidebar.button(
    "Log Out",
    use_container_width=True
):
    logout()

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


# ==========================================
# ADMIN USER MANAGEMENT
# ==========================================

if page == "Admin User Management":

    st.title("👤 Admin User Management")

    if st.session_state.approval_message:
        approval_popup()

    try:
        client = admin_client()

        response = (
            client
            .table("user_profiles")
            .select("*")
            .execute()
        )

        users = response.data or []

        pending = [
            u for u in users
            if str(u.get("status", "")).lower() == "pending"
        ]

        approved = [
            u for u in users
            if str(u.get("status", "")).lower() == "approved"
        ]

        rejected = [
            u for u in users
            if str(u.get("status", "")).lower() == "rejected"
        ]

        metrics = [
            ("Total Users", len(users)),
            ("Pending", len(pending)),
            ("Approved", len(approved)),
            ("Rejected", len(rejected))
        ]

        for col, (label, number) in zip(
            st.columns(4),
            metrics
        ):
            col.metric(label, number)

        tabs = st.tabs([
            "Pending Requests",
            "Approved Users",
            "Rejected Users"
        ])

        groups = [
            pending,
            approved,
            rejected
        ]

        statuses = [
            "pending",
            "approved",
            "rejected"
        ]

        for tab, group, status in zip(
            tabs,
            groups,
            statuses
        ):

            with tab:

                if not group:
                    st.info("No users in this category.")

                for u in group:

                    with st.container(border=True):

                        st.subheader(
                            u.get("full_name") or "User"
                        )

                        st.write(
                            "Username:",
                            u.get("username", "")
                        )

                        st.write(
                            "Email:",
                            u.get("email", "")
                        )

                        st.write(
                            "Registered:",
                            u.get("created_at", "Not available")
                        )

                        st.write(
                            "Status:",
                            status.title()
                        )

                        if status == "pending":

                            a, b = st.columns(2)

                            for col, action in [
                                (a, "approved"),
                                (b, "rejected")
                            ]:

                                button_name = (
                                    "Approve"
                                    if action == "approved"
                                    else "Reject"
                                )

                                if col.button(
                                    button_name,
                                    key=action + str(u["id"])
                                ):

                                    try:
                                        result = (
                                            client
                                            .table("user_profiles")
                                            .update({
                                                "status": action
                                            })
                                            .eq("id", u["id"])
                                            .eq("status", "pending")
                                            .execute()
                                        )

                                        if result.data:

                                            st.session_state.approval_message = (
                                                f"{u.get('full_name', 'User')} "
                                                f"has been {action}."
                                            )

                                            st.rerun()

                                        else:

                                            st.warning(
                                                "Request was not updated. "
                                                "Refresh and check status."
                                            )

                                    except Exception as e:

                                        st.error(
                                            "Unable to update user."
                                        )

                                        show_database_error(e)

    except Exception as e:

        st.error("Unable to load user requests.")
        show_database_error(e)

    st.stop()


# ==========================================
# DATASET PATH
# ==========================================

BASE_DIR = Path(__file__).parent
DATASET_DIR = BASE_DIR / "dataset"


# ==========================================
# DATA PREPARATION
# ==========================================

def prepare_sales_data(df):

    df = df.copy()
    df.columns = df.columns.astype(str).str.strip()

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
        "invoicedate": "InvoiceDate",
        "country": "Country",
        "revenue": "Revenue"
    }

    for col in list(df.columns):

        target = aliases.get(
            col.lower()
            .replace(" ", "_")
            .replace("-", "_")
        )

        if (
            target
            and target != col
            and target not in df.columns
        ):

            df = df.rename(columns={col: target})

    for col in ["Quantity", "UnitPrice", "Revenue"]:

        if col in df:

            df[col] = pd.to_numeric(
                df[col],
                errors="coerce"
            ).replace(
                [np.inf, -np.inf],
                np.nan
            )

    if {"Quantity", "UnitPrice"}.issubset(df.columns):

        df["Revenue"] = (
            df["Quantity"] * df["UnitPrice"]
        )

    if "InvoiceDate" in df:

        df["InvoiceDate"] = pd.to_datetime(
            df["InvoiceDate"],
            errors="coerce",
            format="mixed"
        )

        df["YearMonth"] = (
            df["InvoiceDate"]
            .dt.to_period("M")
            .astype(str)
        )

    return df


# ==========================================
# LOAD DATASETS
# ==========================================

@st.cache_data
def load_data():

    sales = prepare_sales_data(
        pd.read_csv(
            DATASET_DIR / "final_business_dataset.csv"
        )
    )

    customers = pd.read_csv(
        DATASET_DIR / "customer_segments.csv"
    )

    rules = pd.read_csv(
        DATASET_DIR / "product_recommendations.csv"
    )

    customers.columns = customers.columns.str.strip()
    rules.columns = rules.columns.str.strip()

    rules = rules.rename(columns={
        "antecedents": "Product",
        "consequents": "Recommended_Product",
        "confidence": "Confidence (%)",
        "lift": "Lift"
    })

    if "Confidence (%)" in rules.columns:

        rules["Confidence (%)"] = pd.to_numeric(
            rules["Confidence (%)"],
            errors="coerce"
        ) * 100

    if "Lift" in rules.columns:

        rules["Lift"] = pd.to_numeric(
            rules["Lift"],
            errors="coerce"
        )

    return sales, customers, rules
# ==========================================
# PDF REPORT GENERATOR
# ==========================================

def build_analysis_pdf(
    data,
    product_sales,
    segments=None,
    rules=None,
    score=None
):

    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.pagesizes import A4

    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle
    )

    from xml.sax.saxutils import escape

    buf = io.BytesIO()

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    story = []

    def p(v, style="BodyText"):
        return Paragraph(
            escape(str(v)),
            styles[style]
        )

    def table(rows, widths):

        t = Table(
            [[p(v) for v in row] for row in rows],
            colWidths=widths,
            repeatRows=1,
            hAlign="LEFT"
        )

        t.setStyle(TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#DCEAF7")
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.lightgrey
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP"
            )
        ]))

        return t

    story += [
        p("Business Analysis Report", "Title"),
        p("Real-Time Data Analyzer"),
        Spacer(1, 12),
        p("Business Summary", "Heading2")
    ]

    story.append(table([
        ["Metric", "Value"],
        [
            "Total revenue (GBP)",
            f"£{data['Revenue'].sum():,.2f}"
        ],
        [
            "Total units",
            f"{data['Quantity'].sum():,.0f}"
        ],
        [
            "Unique products",
            data["Description"].nunique()
        ],
        [
            "Silhouette score",
            f"{score:.3f}"
            if score is not None
            else "Unavailable"
        ]
    ], [250, 240]))

    story.append(
        p("Top Products by Revenue", "Heading2")
    )

    top = product_sales.sort_values(
        ascending=False
    ).head(8)

    if len(top):

        story.append(table(
            [["Product", "Revenue"]] + [
                [name, f"£{val:,.2f}"]
                for name, val in top.items()
            ],
            [330, 160]
        ))

    else:
        story.append(p("No product sales available."))

    story.append(p("Business Insights", "Heading2"))

    if len(top):

        story.append(
            p("Highest revenue product: " + str(top.index[0]))
        )

    story.append(
        p(
            "Review high-revenue products for promotion "
            "and use association rules for cross-selling."
        )
    )

    story.append(
        p("Customer Segmentation (K-Means)", "Heading2")
    )

    if segments is not None and "Cluster" in segments:

        counts = (
            segments["Cluster"]
            .value_counts()
            .sort_index()
        )

        story.append(table(
            [["Cluster", "Customers"]] + [
                [k, v] for k, v in counts.items()
            ],
            [245, 245]
        ))

        story.append(
            p(
                "Cluster numbers are labels, not rankings. "
                "Silhouette is not accuracy."
            )
        )

    else:
        story.append(p("Segmentation unavailable."))

    story.append(
        p("Product Recommendations (Apriori)", "Heading2")
    )

    if rules is not None and not rules.empty:

        rows = [[
            "Product",
            "Recommended product",
            "Confidence",
            "Lift"
        ]]

        for _, r in rules.head(10).iterrows():

            rows.append([
                r["Product"],
                r["Recommended_Product"],
                f"{r['Confidence (%)']:.1f}%",
                f"{r['Lift']:.2f}"
            ])

        story.append(
            table(rows, [145, 145, 105, 95])
        )

        story.append(
            p(
                "Confidence and lift describe associations, "
                "not prediction accuracy."
            )
        )

    else:

        story.append(
            p("No qualifying recommendation rules available.")
        )

    doc.build(story)

    return buf.getvalue()


# ==========================================
# LOAD PROJECT DATA
# ==========================================

try:

    sales_df, customer_df, recommendation_df = load_data()

    required = [
        "InvoiceNo",
        "Quantity",
        "UnitPrice",
        "Revenue",
        "Description",
        "Country",
        "CustomerID",
        "InvoiceDate",
        "YearMonth"
    ]

    missing = [
        c for c in required
        if c not in sales_df
    ]

    if missing:

        st.error(
            "Missing sales columns: " + ", ".join(missing)
        )

        st.stop()

except Exception as e:

    st.error(
        "Unable to load project datasets. "
        "Check the dataset folder."
    )

    st.code(str(e))
    st.stop()


# ==========================================
# HOME PAGE
# ==========================================

if page == "Home":

    st.title("📊 " + APP_TITLE)

    st.subheader(
        "From Data to Decisions: The Power of Machine "
        "Learning in Business Recommendations"
    )

    st.success(
        "Your Business Recommendation System is ready!"
    )

    values = [
        (
            "Total Revenue",
            f"£{sales_df['Revenue'].sum():,.2f}"
        ),
        (
            "Total Orders",
            f"{sales_df['InvoiceNo'].nunique():,}"
        ),
        (
            "Total Customers",
            f"{sales_df['CustomerID'].nunique():,}"
        ),
        (
            "Unique Products",
            f"{sales_df['Description'].nunique():,}"
        ),
        (
            "Countries",
            f"{sales_df['Country'].nunique():,}"
        ),
        (
            "Recommendation Rules",
            f"{len(recommendation_df):,}"
        )
    ]

    for i in (0, 3):

        for col, (label, val) in zip(
            st.columns(3),
            values[i:i+3]
        ):
            col.metric(label, val)

    st.subheader("Project Modules")

    st.write(
        "Data Analysis, Sales Visualizations, "
        "Customer Segmentation (K-Means), "
        "Product Recommendations (Apriori), "
        "Business Insights, Download Reports, "
        "Real-Time Data Analyzer."
    )


# ==========================================
# DATA ANALYSIS
# ==========================================

elif page == "Data Analysis":

    st.title("📊 Data Analysis")

    country = st.selectbox(
        "Select Country",
        ["All Countries"] + sorted(
            set(sales_df["Country"].dropna()) | {"India"}
        )
    )

    d = (
        sales_df
        if country == "All Countries"
        else sales_df[sales_df["Country"] == country]
    )

    if d.empty:

        st.warning(
            f"No sales records available for {country}."
        )

    else:

        a, b, c = st.columns(3)

        a.metric(
            "Total Revenue",
            f"£{d['Revenue'].sum():,.2f}"
        )

        b.metric(
            "Total Orders",
            d["InvoiceNo"].nunique()
        )

        c.metric(
            "Unique Products",
            d["Description"].nunique()
        )

        st.subheader("Sales Dataset Preview")

        st.dataframe(
            d.head(50),
            use_container_width=True
        )

        st.write("Total Records:", len(d))

        st.write(
            "Available Columns:",
            d.columns.tolist()
        )


# ==========================================
# VISUALIZATIONS
# ==========================================

elif page == "Visualizations":

    st.title("📈 Sales Visualizations")

    st.subheader("Monthly Revenue Analysis")

    st.line_chart(
        sales_df.groupby("YearMonth")["Revenue"]
        .sum()
        .sort_index()
    )

    st.subheader("Top 10 Best-Selling Products")

    st.bar_chart(
        sales_df.groupby("Description")["Quantity"]
        .sum()
        .nlargest(10)
    )

    st.subheader("Top 10 Countries by Revenue")

    st.bar_chart(
        sales_df.groupby("Country")["Revenue"]
        .sum()
        .nlargest(10)
    )


# ==========================================
# CUSTOMER SEGMENTATION
# ==========================================

elif page == "Customer Segmentation":

    st.title("👥 Customer Segmentation")

    st.write(
        "Customers grouped using K-Means clustering."
    )

    if "Customer_Segment" in customer_df:

        counts = customer_df["Customer_Segment"].value_counts()

        st.bar_chart(counts)

        for name, n in counts.items():

            st.write(
                f"{name}: {n:,} customers "
                f"({n / len(customer_df) * 100:.2f}%)"
            )

    elif "Cluster" in customer_df:

        counts = customer_df["Cluster"].value_counts()
        st.bar_chart(counts)

    else:

        st.warning(
            "Customer segmentation column is missing."
        )

    st.dataframe(
        customer_df,
        use_container_width=True
    )


# ==========================================
# PRODUCT RECOMMENDATIONS
# ==========================================

# ==========================================
# PRODUCT RECOMMENDATIONS
# ==========================================

elif page == "Product Recommendations":

    st.header("Product Recommendations")

    try:
        df = recommendation_df.copy()

        df = df.rename(columns={
            "antecedents": "Product",
            "consequents": "Recommended_Product"
        })

        required_columns = [
            "Product",
            "Recommended_Product",
            "Confidence (%)",
            "Lift"
        ]

        if all(col in df.columns for col in required_columns):

            df = df.dropna(subset=required_columns)

            df = df.sort_values(
                by=["Confidence (%)", "Lift"],
                ascending=False
            )

            st.subheader("Get Product Recommendations")

            products = sorted(df["Product"].astype(str).unique())

            selected_product = st.selectbox(
                "Select a Product",
                products
            )

            if st.button("Get Recommendations"):

                recommendations = df[
                    df["Product"].astype(str) == selected_product
                ]

                if not recommendations.empty:

                    st.success("Recommendations generated successfully!")

                    st.dataframe(
                        recommendations[required_columns].head(5),
                        use_container_width=True
                    )

                else:
                    st.warning("No recommendations available.")

            st.subheader("Top 5 Product Recommendations")

            st.dataframe(
                df[required_columns].head(5),
                use_container_width=True
            )

        else:
            st.error("Required recommendation columns are missing.")

    except Exception as e:
        st.error(f"Error loading recommendations: {e}")
# BUSINESS INSIGHTS
# ==========================================

elif page == "Business Insights":

    st.title("💡 Business Insights")

    total = sales_df["Revenue"].sum()
    orders = sales_df["InvoiceNo"].nunique()

    a, b = st.columns(2)

    a.metric(
        "Total Revenue",
        f"£{total:,.2f}"
    )

    b.metric(
        "Average Order Value",
        f"£{total / orders if orders else 0:,.2f}"
    )

    insights = [
        (
            "Top-Selling Product",
            "Description",
            "Quantity"
        ),
        (
            "Highest Revenue Country",
            "Country",
            "Revenue"
        ),
        (
            "Best Revenue Month",
            "YearMonth",
            "Revenue"
        )
    ]

    for label, col, val in insights:

        s = sales_df.groupby(col)[val].sum()

        st.write(
            label + ":",
            s.idxmax() if len(s) else "N/A"
        )

    st.subheader("Business Recommendations")

    st.write(
        "Promote best-selling products, offer incentives "
        "to at-risk customers, reward loyal customers, "
        "use cross-selling, focus on high-revenue countries "
        "and review monthly trends."
    )


# ==========================================
# DOWNLOAD REPORTS
# ==========================================

# ==========================================
# DOWNLOAD REPORTS
# ==========================================
elif page == "Download Reports":

    import io
    import zipfile
    from pathlib import Path

    st.title("📥 Download Reports")

    st.write(
        "Download business analytics reports "
        "for further analysis."
    )

    st.divider()

    st.subheader("Available Reports")

    report_type = st.selectbox(
        "Select Report Type",
        [
            "Sales Report",
            "Customer Segmentation Report",
            "Product Recommendations Report",
            "Complete Business Report"
        ]
    )

    st.subheader("Report Format")

    report_format = st.radio(
        "Select Format",
        ["CSV", "Excel"]
    )

    st.divider()

    try:

        def load_report_file(filename):
            paths = [
                Path("dataset") / filename,
                Path("notebooks") / filename
            ]

            for path in paths:
                if path.is_file():
                    return pd.read_csv(path)

            raise FileNotFoundError(
                f"{filename} not found in dataset or notebooks folder."
            )

        if report_type == "Sales Report":

            report_data = load_report_file(
                "final_business_dataset.csv"
            )

            file_name = "Sales_Report"

        elif report_type == "Customer Segmentation Report":

            report_data = load_report_file(
                "customer_segments.csv"
            )

            file_name = "Customer_Segmentation_Report"

        elif report_type == "Product Recommendations Report":

            report_data = load_report_file(
                "product_recommendations.csv"
            )

            file_name = "Product_Recommendations_Report"

        else:

            sales = load_report_file(
                "final_business_dataset.csv"
            )

            customers = load_report_file(
                "customer_segments.csv"
            )

            rules = load_report_file(
                "product_recommendations.csv"
            )

            report_data = sales
            file_name = "Complete_Business_Report"

        st.subheader("Report Preview")

        col1, col2 = st.columns(2)

        col1.metric("Total Records", len(report_data))
        col2.metric("Total Columns", len(report_data.columns))

        st.dataframe(
            report_data.head(10),
            use_container_width=True
        )

        st.divider()

        if report_type == "Complete Business Report":

            zip_buffer = io.BytesIO()

            with zipfile.ZipFile(
                zip_buffer,
                "w",
                zipfile.ZIP_DEFLATED
            ) as zip_file:

                zip_file.writestr(
                    "Sales_Report.csv",
                    sales.to_csv(index=False)
                )

                zip_file.writestr(
                    "Customer_Segmentation_Report.csv",
                    customers.to_csv(index=False)
                )

                zip_file.writestr(
                    "Product_Recommendations_Report.csv",
                    rules.to_csv(index=False)
                )

            st.download_button(
                label="Download Complete Report",
                data=zip_buffer.getvalue(),
                file_name="Complete_Business_Report.zip",
                mime="application/zip"
            )

        elif report_format == "CSV":

            csv_data = report_data.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                label="Download CSV Report",
                data=csv_data,
                file_name=f"{file_name}.csv",
                mime="text/csv"
            )

        else:

            excel_buffer = io.BytesIO()

            with pd.ExcelWriter(
                excel_buffer,
                engine="openpyxl"
            ) as writer:

                report_data.to_excel(
                    writer,
                    index=False,
                    sheet_name="Report"
                )

            st.download_button(
                label="Download Excel Report",
                data=excel_buffer.getvalue(),
                file_name=f"{file_name}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

    except Exception as e:

        st.error(f"Error loading report: {e}")
# ==========================================
# REAL-TIME DATA ANALYZER
# ==========================================

elif page == "Real-Time Data Analyzer":

    st.title("Real-Time Data Analyzer")

    st.info(
        "Analyze new data without overwriting "
        "the project datasets."
    )

    mode = st.radio(
        "Choose Input Method",
        [
            "Manual Data Entry",
            "Upload CSV or Excel"
        ]
    )

    if st.session_state.get("analyzer_mode") != mode:

        st.session_state.analyzer_mode = mode

        st.session_state.pop("analyzer_data", None)
        st.session_state.pop("analyzer_ml_run", None)
        st.session_state.pop("rf_result", None)

    new = None

    # ======================================
    # MANUAL DATA ENTRY
    # ======================================

    if mode == "Manual Data Entry":

        n = st.number_input(
            "Number of Records",
            min_value=1,
            max_value=100,
            value=1,
            step=1
        )

        with st.form("manual_data_form"):

            records = []

            for i in range(int(n)):

                st.markdown(f"**Record {i+1}**")

                a, b, c = st.columns(3)

                invoice = a.text_input(
                    "Invoice Number",
                    value=f"INV-{i+1}",
                    key=f"invoice_{i}"
                )

                product = b.text_input(
                    "Product Name",
                    value="Product A",
                    key=f"product_{i}"
                )

                qty = c.number_input(
                    "Quantity",
                    min_value=1,
                    value=1,
                    step=1,
                    key=f"qty_{i}"
                )

                a, b, c = st.columns(3)

                price = a.number_input(
                    "Unit Price",
                    min_value=0.0,
                    value=10.0,
                    key=f"price_{i}"
                )

                customer = b.text_input(
                    "Customer ID",
                    value=f"CUST-{i+1}",
                    key=f"customer_{i}"
                )

                country = c.text_input(
                    "Country",
                    value="India",
                    key=f"country_{i}"
                )

                date = st.date_input(
                    "Invoice Date",
                    key=f"date_{i}"
                )

                records.append(dict(
                    InvoiceNo=invoice,
                    Description=product,
                    Quantity=qty,
                    UnitPrice=price,
                    CustomerID=customer,
                    Country=country,
                    InvoiceDate=date
                ))

            submitted = st.form_submit_button(
                "Analyze Manual Data"
            )

        if submitted:

            if any(
                not str(r["Description"]).strip()
                or not str(r["InvoiceNo"]).strip()
                for r in records
            ):

                st.error(
                    "Enter an invoice and product for every record."
                )

            else:

                new = pd.DataFrame(records)

    # ======================================
    # FILE UPLOAD
    # ======================================

    else:

        upload = st.file_uploader(
            "Upload CSV or Excel",
            type=["csv", "xlsx"]
        )

        if upload is not None:

            try:

                if upload.name.lower().endswith(".csv"):
                    df = pd.read_csv(upload)

                else:
                    df = pd.read_excel(upload)

                df = prepare_sales_data(df)

                st.dataframe(
                    df.head(20),
                    use_container_width=True
                )

                missing = [
                    c for c in [
                        "Quantity",
                        "UnitPrice",
                        "Description",
                        "Country"
                    ]
                    if c not in df
                ]

                if missing:

                    st.error(
                        "Missing columns: " + ", ".join(missing)
                    )

                elif st.button("Analyze Uploaded Data"):

                    new = df

            except Exception as e:

                st.error(
                    f"Unable to read file: {e}"
                )

    if new is not None:

        st.session_state.analyzer_data = (
            prepare_sales_data(new)
        )

        st.session_state.analyzer_ml_run = False
        st.session_state.pop("rf_result", None)

    d = st.session_state.get("analyzer_data")

    if d is not None:

        if d.empty:

            st.warning("No records to analyze.")
            st.stop()

        st.success("Data analyzed successfully!")

        revenue = d["Revenue"].sum()
        units = d["Quantity"].sum()
        products = d["Description"].nunique()

        a, b, c = st.columns(3)

        a.metric(
            "Total Revenue",
            f"£{revenue:,.2f}"
        )

        b.metric(
            "Total Units",
            f"{units:,.0f}"
        )

        c.metric(
            "Unique Products",
            products
        )

        st.dataframe(
            d,
            use_container_width=True
        )

        product_sales = (
            d.groupby("Description")["Revenue"].sum()
        )

        st.subheader("Product Sales Analysis")

        st.bar_chart(
            product_sales.nlargest(20)
        )

        st.download_button(
            "Download Analyzed Data (CSV)",
            d.to_csv(index=False).encode(),
            file_name="realtime_analysis.csv",
            mime="text/csv"
        )

        try:

            st.download_button(
                "Download Business Summary PDF",
                build_analysis_pdf(d, product_sales),
                file_name="business_summary.pdf",
                mime="application/pdf"
            )

        except Exception as e:

            st.warning(f"PDF export unavailable: {e}")

        st.markdown("---")

        st.subheader("Machine Learning Analysis")

        if st.button("Run Machine Learning Analysis"):
            st.session_state.analyzer_ml_run = True

        if st.session_state.get("analyzer_ml_run", False):

            segments = None
            rules = None
            score = None

            # ==============================
            # K-MEANS CLUSTERING
            # ==============================

            st.markdown(
                "**1. K-Means Customer Segmentation**"
            )

            if {
                "CustomerID",
                "InvoiceNo",
                "InvoiceDate"
            }.issubset(d.columns):

                try:

                    from sklearn.cluster import KMeans
                    from sklearn.preprocessing import StandardScaler
                    from sklearn.metrics import silhouette_score

                    v = d.dropna(
                        subset=[
                            "CustomerID",
                            "InvoiceNo",
                            "InvoiceDate"
                        ]
                    ).copy()

                    v = v[
                        (v["Quantity"] > 0)
                        & (v["Revenue"] > 0)
                    ]

                    if len(v):

                        r = v.groupby("CustomerID").agg(
                            LastPurchase=("InvoiceDate", "max"),
                            Frequency=("InvoiceNo", "nunique"),
                            Monetary=("Revenue", "sum")
                        )

                        r["Recency"] = (
                            v["InvoiceDate"].max()
                            + pd.Timedelta(days=1)
                            - r["LastPurchase"]
                        ).dt.days

                        if len(r) >= 3:

                            x = StandardScaler().fit_transform(
                                np.log1p(
                                    r[[
                                        "Recency",
                                        "Frequency",
                                        "Monetary"
                                    ]]
                                )
                            )

                            k = min(
                                4,
                                len(r) - 1,
                                len(np.unique(x, axis=0))
                            )

                            if k >= 2:

                                labels = KMeans(
                                    n_clusters=k,
                                    random_state=42,
                                    n_init=10
                                ).fit_predict(x)

                                r["Cluster"] = labels
                                segments = r.reset_index()

                                st.dataframe(
                                    segments,
                                    use_container_width=True
                                )

                                try:

                                    score = silhouette_score(
                                        x,
                                        labels,
                                        sample_size=min(
                                            1000,
                                            len(r)
                                        ),
                                        random_state=42
                                    )

                                    st.metric(
                                        "Silhouette Score",
                                        f"{score:.3f}"
                                    )

                                except ValueError:

                                    st.info(
                                        "Silhouette score unavailable "
                                        "for this sample."
                                    )

                                st.caption(
                                    "Cluster numbers are labels, "
                                    "not rankings. Silhouette is "
                                    "not accuracy."
                                )

                                st.download_button(
                                    "Download Customer Segments",
                                    segments.to_csv(
                                        index=False
                                    ).encode(),
                                    file_name=(
                                        "customer_segments_analysis.csv"
                                    ),
                                    mime="text/csv"
                                )

                            else:

                                st.info(
                                    "Not enough distinct customer profiles."
                                )

                        else:

                            st.info(
                                "At least three customers are required."
                            )

                    else:

                        st.info("No valid dated purchases.")

                except Exception as e:

                    st.warning(
                        f"Clustering unavailable: {e}"
                    )

            else:

                st.info(
                    "CustomerID, InvoiceNo and InvoiceDate are required."
                )

            # ==============================
            # RANDOM FOREST
            # ==============================

            st.markdown(
                "**2. Random Forest Classification**"
            )

            candidates = [
                c for c in d.columns
                if c not in ["InvoiceDate", "YearMonth"]
                and 2 <= d[c].nunique(dropna=True)
                <= min(20, max(2, len(d) // 2))
            ]

            target = None

            if len(d) >= 10 and candidates:

                target = st.selectbox(
                    "Choose Target Column",
                    candidates,
                    key="rf_target"
                )

                if st.button("Evaluate Random Forest"):

                    st.session_state.pop("rf_result", None)

                    try:

                        from sklearn.ensemble import RandomForestClassifier
                        from sklearn.model_selection import train_test_split
                        from sklearn.impute import SimpleImputer

                        from sklearn.metrics import (
                            accuracy_score,
                            precision_score,
                            recall_score,
                            f1_score
                        )

                        v = d.dropna(subset=[target])
                        y = v[target].astype(str)

                        x = (
                            v.drop(columns=[target])
                            .select_dtypes(include="number")
                            .replace([np.inf, -np.inf], np.nan)
                            .dropna(axis=1, how="all")
                        )

                        if (
                            x.empty
                            or y.nunique() < 2
                            or y.value_counts().min() < 2
                        ):

                            raise ValueError(
                                "Need numeric features and at least "
                                "two records per class."
                            )

                        xt, xv, yt, yv = train_test_split(
                            x,
                            y,
                            test_size=0.25,
                            random_state=42,
                            stratify=y
                        )

                        imp = SimpleImputer(
                            strategy="median"
                        )

                        xt = imp.fit_transform(xt)
                        xv = imp.transform(xv)

                        model = RandomForestClassifier(
                            n_estimators=100,
                            random_state=42,
                            class_weight="balanced"
                        )

                        model.fit(xt, yt)
                        pred = model.predict(xv)

                        st.session_state.rf_result = {
                            "target": target,
                            "Accuracy": accuracy_score(
                                yv, pred
                            ),
                            "Precision": precision_score(
                                yv,
                                pred,
                                average="weighted",
                                zero_division=0
                            ),
                            "Recall": recall_score(
                                yv,
                                pred,
                                average="weighted",
                                zero_division=0
                            ),
                            "F1 Score": f1_score(
                                yv,
                                pred,
                                average="weighted",
                                zero_division=0
                            )
                        }

                    except Exception as e:

                        st.warning(
                            f"Random Forest unavailable: {e}"
                        )

                result = st.session_state.get("rf_result")

                if result and result["target"] == target:

                    for col, key in zip(
                        st.columns(4),
                        [
                            "Accuracy",
                            "Precision",
                            "Recall",
                            "F1 Score"
                        ]
                    ):

                        col.metric(
                            key,
                            f"{result[key] * 100:.2f}%"
                        )

                    st.caption(
                        "Weighted metrics on held-out test data. "
                        "Avoid targets derived from the input features."
                    )

            else:

                st.info(
                    "Random Forest needs at least 10 rows "
                    "and a suitable target column."
                )

            # ==============================
            # APRIORI
            # ==============================

            st.markdown(
                "**3. Apriori Association Rules**"
            )

            if "InvoiceNo" in d:

                try:

                    from mlxtend.frequent_patterns import apriori

                    v = d[
                        (d["Quantity"] > 0)
                        & (d["Revenue"] > 0)
                    ].dropna(
                        subset=["InvoiceNo", "Description"]
                    )

                    top = (
                        v["Description"]
                        .value_counts()
                        .head(40)
                        .index
                    )

                    v = v[
                        v["Description"].isin(top)
                    ]

                    invoices = (
                        v["InvoiceNo"]
                        .drop_duplicates()
                        .tail(2000)
                    )

                    v = v[
                        v["InvoiceNo"].isin(invoices)
                    ]

                    basket = pd.crosstab(
                        v["InvoiceNo"],
                        v["Description"]
                    ).gt(0)

                    st.caption(
                        f"Up to 40 products and 2,000 invoices; "
                        f"{len(basket):,} baskets used."
                    )

                    if (
                        len(basket) >= 2
                        and basket.shape[1] >= 2
                    ):

                        sets = apriori(
                            basket,
                            min_support=0.02,
                            use_colnames=True,
                            max_len=2
                        )

                        supports = dict(
                            zip(
                                sets["itemsets"],
                                sets["support"]
                            )
                        )

                        rows = []

                        for items, support in supports.items():

                            if len(items) == 2:

                                a, b = tuple(items)

                                for first, second in [
                                    (a, b),
                                    (b, a)
                                ]:

                                    sa = supports.get(
                                        frozenset([first]),
                                        0
                                    )

                                    sb = supports.get(
                                        frozenset([second]),
                                        0
                                    )

                                    if (
                                        sa
                                        and sb
                                        and support / sa >= 0.1
                                    ):

                                        rows.append({
                                            "Product": first,
                                            "Recommended_Product": second,
                                            "Support": support,
                                            "Confidence (%)": (
                                                100 * support / sa
                                            ),
                                            "Lift": (
                                                support / sa / sb
                                            )
                                        })

                        if rows:

                            rules = pd.DataFrame(
                                rows
                            ).sort_values(
                                "Lift",
                                ascending=False
                            )

                            st.dataframe(
                                rules,
                                use_container_width=True
                            )

                            st.download_button(
                                "Download Recommendation Rules",
                                rules.to_csv(
                                    index=False
                                ).encode(),
                                file_name="recommendation_rules.csv",
                                mime="text/csv"
                            )

                        else:

                            st.info(
                                "No rules meet the thresholds."
                            )

                    else:

                        st.info(
                            "At least two baskets and two products "
                            "are needed."
                        )

                except Exception as e:

                    st.warning(
                        f"Apriori unavailable: {e}"
                    )

            else:

                st.info(
                    "InvoiceNo is required for Apriori."
                )

            # ==============================
            # COMPLETE REPORT
            # ==============================

            st.markdown("---")

            st.subheader(
                "Download Complete Analysis Report"
            )

            summary = {
                "Total Revenue (GBP)": revenue,
                "Total Units": units,
                "Unique Products": products,
                "Silhouette Score": (
                    score
                    if score is not None
                    else "Unavailable"
                )
            }

            result = st.session_state.get("rf_result")

            if (
                result
                and target is not None
                and result["target"] == target
            ):

                summary.update({
                    "RF " + k: v
                    for k, v in result.items()
                })

            buf = io.BytesIO()

            with zipfile.ZipFile(
                buf,
                "w",
                zipfile.ZIP_DEFLATED
            ) as z:

                z.writestr(
                    "business_summary.csv",
                    pd.DataFrame([summary]).to_csv(index=False)
                )

                z.writestr(
                    "analyzed_data.csv",
                    d.to_csv(index=False)
                )

                z.writestr(
                    "product_sales.csv",
                    product_sales.rename("Revenue")
                    .reset_index()
                    .to_csv(index=False)
                )

                if segments is not None:

                    z.writestr(
                        "customer_segments.csv",
                        segments.to_csv(index=False)
                    )

                if rules is not None:

                    z.writestr(
                        "recommendation_rules.csv",
                        rules.to_csv(index=False)
                    )

            st.download_button(
                "Download Complete Analysis Report (ZIP)",
                buf.getvalue(),
                file_name="complete_business_analysis.zip",
                mime="application/zip"
            )

            try:

                st.download_button(
                    "Download Analysis Report (PDF)",
                    build_analysis_pdf(
                        d,
                        product_sales,
                        segments,
                        rules,
                        score
                    ),
                    file_name="business_analysis_report.pdf",
                    mime="application/pdf"
                )

            except Exception as e:

                st.warning(
                    f"PDF export unavailable: {e}"
                )


# ==========================================
# FOOTER
# ==========================================

st.markdown("---")

st.caption(
    "Data to Decision - Business Recommendation System "
    "| Machine Learning Project"
)