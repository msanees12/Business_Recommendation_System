import streamlit as st
import pandas as pd
from pathlib import Path
import hashlib
import hmac
import io

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Business Recommendation System",
    page_icon="📊",
    layout="wide"
)

# ==========================================
# DASHBOARD THEME
# ==========================================

st.markdown("""
<style>
.stApp {
    background-color: #F5F8FC;
    color: #183153;
}
h1, h2, h3, h4 {
    color: #123B66 !important;
}
[data-testid="stSidebar"] {
    background-color: #E8F1FB;
}
[data-testid="stMetric"] {
    background-color: white;
    border: 1px solid #D5E2F0;
    padding: 15px;
    border-radius: 12px;
}
.stButton > button {
    background-color: #1769AA;
    color: white;
    border-radius: 8px;
}
.stButton > button:hover {
    background-color: #0F4C81;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# LOGIN AUTHENTICATION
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
            calculated_hash, expected_hash
        )

    except (ValueError, TypeError):
        return False


def authenticate(username, password):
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

    return None


if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "role" not in st.session_state:
    st.session_state.role = ""


if not st.session_state.authenticated:

    st.title("📊 Business Recommendation System")

    st.subheader("Sign in to your dashboard")

    with st.form("login_form"):

        username = st.text_input("Username")

        password = st.text_input(
            "Password",
            type="password"
        )

        submitted = st.form_submit_button("Sign In")

    if submitted:

        role = authenticate(username.strip(), password)

        if role:

            st.session_state.authenticated = True
            st.session_state.username = username.strip()
            st.session_state.role = role

            st.rerun()

        else:

            st.error("Incorrect username or password.")

    st.stop()

# ==========================================
# DATASET PATHS
# ==========================================

BASE_DIR = Path(__file__).parent
DATASET_DIR = BASE_DIR / "dataset"

SALES_PATH = DATASET_DIR / "final_business_dataset.csv"

CUSTOMER_PATH = DATASET_DIR / "customer_segments.csv"

RECOMMENDATION_PATH = (
    DATASET_DIR / "product_recommendations.csv"
)

# ==========================================
# DATA CLEANING FUNCTION
# ==========================================

def prepare_sales_data(df):

    df = df.copy()

    df.columns = df.columns.str.strip()

    if "Quantity" in df.columns:

        df["Quantity"] = pd.to_numeric(
            df["Quantity"], errors="coerce"
        ).fillna(0)

    if "UnitPrice" in df.columns:

        df["UnitPrice"] = pd.to_numeric(
            df["UnitPrice"], errors="coerce"
        ).fillna(0)

    if "Quantity" in df.columns and "UnitPrice" in df.columns:

        df["Revenue"] = (
            df["Quantity"] * df["UnitPrice"]
        )

    if "InvoiceDate" in df.columns:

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

    sales = pd.read_csv(SALES_PATH)

    customers = pd.read_csv(CUSTOMER_PATH)

    recommendations = pd.read_csv(
        RECOMMENDATION_PATH
    )

    sales = prepare_sales_data(sales)

    customers.columns = customers.columns.str.strip()

    recommendations.columns = (
        recommendations.columns.str.strip()
    )

    return sales, customers, recommendations


try:

    sales_df, customer_df, recommendation_df = load_data()

except Exception as e:

    st.error("Unable to load project datasets.")

    st.write("Please check the dataset folder in GitHub.")

    st.code(str(e))

    st.stop()


required_sales_columns = [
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

missing_columns = [
    col for col in required_sales_columns
    if col not in sales_df.columns
]

if missing_columns:

    st.error("The sales dataset is missing required columns.")

    st.write("Missing columns:", missing_columns)

    st.write("Available columns:", sales_df.columns.tolist())

    st.stop()

# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

st.sidebar.title("📊 Business Dashboard")

st.sidebar.markdown(
    f"**Signed in:** {st.session_state.username}"
)

st.sidebar.write(
    f"Role: {st.session_state.role.title()}"
)

if st.sidebar.button("Log Out"):

    st.session_state.authenticated = False
    st.session_state.username = ""
    st.session_state.role = ""

    st.rerun()

st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigation",
    [
        "Home",
        "Data Analysis",
        "Visualizations",
        "Customer Segmentation",
        "Product Recommendations",
        "Business Insights",
        "Download Reports",
        "🚀 Real-Time Data Analyzer"
    ]
)

st.sidebar.markdown("---")

st.sidebar.info(
    "Machine Learning Based Business Recommendation System"
)

# ==========================================
# HOME PAGE
# ==========================================

if page == "Home":

    st.title("📊 Business Recommendation System")

    st.subheader(
        "From Data to Decisions: The Power of Machine Learning "
        "in Business Recommendations"
    )

    st.success(
        "Your Business Recommendation System is ready!"
    )

    total_revenue = sales_df["Revenue"].sum()

    total_orders = sales_df["InvoiceNo"].nunique()

    total_customers = sales_df["CustomerID"].nunique()

    total_products = sales_df["Description"].nunique()

    total_countries = sales_df["Country"].nunique()

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Revenue", f"£{total_revenue:,.2f}")

    col2.metric("Total Orders", f"{total_orders:,}")

    col3.metric("Total Customers", f"{total_customers:,}")

    col4, col5, col6 = st.columns(3)

    col4.metric("Unique Products", f"{total_products:,}")

    col5.metric("Countries", f"{total_countries:,}")

    col6.metric(
        "Recommendation Rules",
        f"{len(recommendation_df):,}"
    )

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
            f"No sales records available for {selected_country}."
        )

    else:

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Revenue",
            f"£{filtered_df['Revenue'].sum():,.2f}"
        )

        col2.metric(
            "Total Orders",
            filtered_df["InvoiceNo"].nunique()
        )

        col3.metric(
            "Unique Products",
            filtered_df["Description"].nunique()
        )

        st.subheader("Sales Dataset Preview")

        st.dataframe(
            filtered_df.head(50),
            use_container_width=True
        )

        st.subheader("Dataset Information")

        st.write("Total Records:", len(filtered_df))

        st.write("Total Columns:", len(filtered_df.columns))

        st.write(
            "Available Columns:",
            filtered_df.columns.tolist()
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
        "Customers are grouped using the K-Means "
        "clustering algorithm."
    )

    if "Customer_Segment" in customer_df.columns:

        segment_counts = (
            customer_df["Customer_Segment"]
            .value_counts()
        )

        st.subheader("Customer Segment Distribution")

        st.bar_chart(segment_counts)

        st.subheader("Customer Segment Details")

        total_customers = len(customer_df)

        for segment, count in segment_counts.items():

            percentage = count / total_customers * 100

            st.write(
                f"**{segment}:** {count:,} customers "
                f"({percentage:.2f}%)"
            )

        st.subheader("Customer Segmentation Dataset")

        st.dataframe(
            customer_df,
            use_container_width=True
        )

    else:

        st.warning(
            "Customer_Segment column is missing."
        )

        st.write(
            "Available columns:",
            customer_df.columns.tolist()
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

    if all(
        col in recommendation_df.columns
        for col in required_columns
    ):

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
                .drop_duplicates("Recommended_Product")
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

    else:

        st.warning(
            "Required recommendation columns are missing."
        )

        st.write(recommendation_df.columns.tolist())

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

    col1, col2 = st.columns(2)

    col1.metric(
        "Total Revenue",
        f"£{total_revenue:,.2f}"
    )

    col2.metric(
        "Average Order Value",
        f"£{average_order_value:,.2f}"
    )

    st.subheader("Important Business Findings")

    st.write("🏆 Top-Selling Product:", top_product)

    st.write("🌍 Highest Revenue Country:", top_country)

    st.write("📅 Best Revenue Month:", best_month)

    st.subheader("Business Recommendations")

    st.write("""
    1. Promote best-selling products.
    2. Provide offers to at-risk customers.
    3. Reward loyal customers.
    4. Use product recommendations for cross-selling.
    5. Focus marketing on high-revenue countries.
    6. Analyze monthly sales trends.
    """)

# ==========================================
# DOWNLOAD REPORTS
# ==========================================

elif page == "Download Reports":

    st.title("📥 Download Reports")

    st.subheader("Sales Dataset")

    st.download_button(
        "Download Sales Dataset",
        sales_df.to_csv(index=False).encode("utf-8"),
        file_name="final_business_dataset.csv",
        mime="text/csv"
    )

    st.subheader("Customer Segmentation Report")

    st.download_button(
        "Download Customer Segments",
        customer_df.to_csv(index=False).encode("utf-8"),
        file_name="customer_segments.csv",
        mime="text/csv"
    )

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

elif page == "🚀 Real-Time Data Analyzer":

    st.title("🚀 Real-Time Data Analyzer")

    st.write(
        "Enter new business data manually or upload "
        "a CSV or Excel file for instant analysis."
    )

    mode = st.radio(
        "Select Data Input Method",
        [
            "Manual Data Entry",
            "Upload CSV or Excel"
        ]
    )

    new_df = None

    if mode == "Manual Data Entry":

        st.subheader("Enter Business Data")

        with st.form("manual_data_form"):

            invoice = st.text_input(
                "Invoice Number",
                value="INV001"
            )

            product = st.text_input(
                "Product Name"
            )

            customer = st.text_input(
                "Customer ID",
                value="1001"
            )

            country = st.text_input(
                "Country",
                value="India"
            )

            quantity = st.number_input(
                "Quantity",
                min_value=1,
                value=1,
                step=1
            )

            price = st.number_input(
                "Unit Price",
                min_value=0.0,
                value=10.0
            )

            date = st.date_input("Invoice Date")

            analyze = st.form_submit_button(
                "Analyze Data"
            )

        if analyze:

            if not product.strip():

                st.error("Please enter a product name.")

            else:

                new_df = pd.DataFrame([{
                    "InvoiceNo": invoice,
                    "Description": product,
                    "CustomerID": customer,
                    "Country": country,
                    "Quantity": quantity,
                    "UnitPrice": price,
                    "InvoiceDate": date
                }])

    else:

        uploaded_file = st.file_uploader(
            "Upload CSV or Excel File",
            type=["csv", "xlsx"]
        )

        if uploaded_file is not None:

            try:

                if uploaded_file.name.lower().endswith(".csv"):

                    uploaded_df = pd.read_csv(uploaded_file)

                else:

                    uploaded_df = pd.read_excel(uploaded_file)

                uploaded_df.columns = (
                    uploaded_df.columns.str.strip()
                )

                st.subheader("Uploaded Data Preview")

                st.dataframe(uploaded_df.head(20))

                required = [
                    "Quantity",
                    "UnitPrice",
                    "Description",
                    "Country"
                ]

                missing = [
                    col for col in required
                    if col not in uploaded_df.columns
                ]

                if missing:

                    st.error(
                        f"Missing required columns: {missing}"
                    )

                elif st.button("Analyze Uploaded Data"):

                    new_df = uploaded_df

            except Exception as e:

                st.error(f"Unable to read file: {e}")

    if new_df is not None:

        new_df = prepare_sales_data(new_df)

        st.success("Data analyzed successfully!")

        st.subheader("Instant Business Analysis")

        revenue = new_df["Revenue"].sum()

        units = new_df["Quantity"].sum()

        products = new_df["Description"].nunique()

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Revenue", f"£{revenue:,.2f}")

        col2.metric("Total Units", f"{units:,.0f}")

        col3.metric("Unique Products", products)

        st.subheader("Analyzed Data")

        st.dataframe(
            new_df,
            use_container_width=True
        )

        st.subheader("Product Sales Analysis")

        product_sales = (
            new_df.groupby("Description")["Revenue"]
            .sum()
        )

        st.bar_chart(product_sales)

        st.subheader("Business Insights")

        st.write(
            f"Total calculated revenue is £{revenue:,.2f}."
        )

        st.write(
            f"Total quantity sold is {units:,.0f}."
        )

        st.download_button(
            "Download Analysis Report",
            new_df.to_csv(index=False).encode("utf-8"),
            file_name="realtime_analysis.csv",
            mime="text/csv"
        )

# ==========================================
# FOOTER
# ==========================================

st.markdown("---")

st.markdown(
    "Business Recommendation System | "
    "Machine Learning Project"
)
