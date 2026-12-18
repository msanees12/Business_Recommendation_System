
import streamlit as st
import pandas as pd
from pathlib import Path

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Business Recommendation System",
    page_icon="📊",
    layout="wide"
)

# --------------------------------------------------
# SKY BLUE AND OLIVE GREEN THEME
# --------------------------------------------------

st.markdown("""
<style>

/* Main background */
.stApp {
    background-color: #87CEEB;
    color: #556B2F;
}

/* All general text */
.stApp p,
.stApp label,
.stApp span,
.stApp li,
.stApp div,
.stApp small {
    color: #556B2F;
}

/* Headings */
h1, h2, h3, h4, h5, h6 {
    color: #556B2F !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #6CB6D8;
}

[data-testid="stSidebar"] * {
    color: #556B2F !important;
}

/* Metric cards */
[data-testid="stMetric"] {
    background-color: #BDE6F5;
    border: 1px solid #6CB6D8;
    padding: 18px;
    border-radius: 12px;
}

[data-testid="stMetricLabel"] {
    color: #556B2F !important;
}

[data-testid="stMetricValue"] {
    color: #556B2F !important;
}

/* Buttons */
.stButton > button {
    background-color: #BDE6F5;
    color: #556B2F !important;
    border: 1px solid #556B2F;
    border-radius: 8px;
    font-weight: bold;
}

.stButton > button:hover {
    background-color: #6CB6D8;
    color: #3D5221 !important;
    border: 1px solid #3D5221;
}

/* Download buttons */
.stDownloadButton > button {
    background-color: #BDE6F5;
    color: #556B2F !important;
    border: 1px solid #556B2F;
    border-radius: 8px;
    font-weight: bold;
}

/* Input fields */
input, textarea {
    background-color: #EAF8FD !important;
    color: #556B2F !important;
}

/* Dropdown */
[data-baseweb="select"] > div {
    background-color: #EAF8FD !important;
    color: #556B2F !important;
}

/* Data tables */
[data-testid="stDataFrame"] {
    background-color: #EAF8FD;
}

/* Alerts */
[data-testid="stAlert"] {
    color: #556B2F !important;
}

/* Charts */
[data-testid="stVegaLiteChart"] text {
    fill: #556B2F !important;
}

hr {
    border-color: #6CB6D8;
}

</style>
""", unsafe_allow_html=True)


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

st.sidebar.title("📊 Business Dashboard")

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
        "Download Reports"
    ]
)

st.sidebar.markdown("---")

st.sidebar.info(
    "Machine Learning Based Business Recommendation System"
)


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

if page == "Home":

    st.title("📊 Business Recommendation System")

    st.subheader(
        "From Data to Decisions: The Power of Machine Learning in Business Recommendations"
    )

    st.markdown("""
    <div style="
        background-color: #BDE6F5;
        color: #556B2F;
        padding: 18px;
        border-radius: 10px;
        border: 2px solid #6CB6D8;
        font-weight: bold;
        text-align: center;
        font-size: 18px;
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

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Revenue", f"£{total_revenue:,.2f}")
    col2.metric("Total Orders", f"{total_orders:,}")
    col3.metric("Total Customers", f"{total_customers:,}")

    col4, col5, col6 = st.columns(3)

    col4.metric("Unique Products", f"{total_products:,}")
    col5.metric("Countries", f"{total_countries:,}")
    col6.metric("Recommendation Rules", f"{len(recommendation_df):,}")

    st.markdown("---")

    st.subheader("Project Modules")

    st.write("""
    1. Data Analysis
    2. Sales Visualizations
    3. Customer Segmentation using K-Means Clustering
    4. Product Recommendations using Apriori Algorithm
    5. Business Insights
    6. Download Reports
    """)


# --------------------------------------------------
# DATA ANALYSIS PAGE
# --------------------------------------------------

elif page == "Data Analysis":

    st.title("📊 Data Analysis")

    st.write("Explore sales records and business performance.")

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

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Revenue", f"£{total_revenue:,.2f}")
        col2.metric("Total Orders", f"{total_orders:,}")
        col3.metric("Unique Products", f"{total_products:,}")

        st.markdown("---")

        st.subheader("Sales Dataset Preview")

        st.dataframe(
            filtered_df.head(20),
            use_container_width=True
        )

        st.subheader("Dataset Information")

        st.write("Total Records:", f"{len(filtered_df):,}")
        st.write("Total Columns:", len(filtered_df.columns))

        st.write("Available Columns:")
        st.write(", ".join(filtered_df.columns))


# --------------------------------------------------
# VISUALIZATIONS PAGE
# --------------------------------------------------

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


# --------------------------------------------------
# CUSTOMER SEGMENTATION PAGE
# --------------------------------------------------

elif page == "Customer Segmentation":

    st.title("👥 Customer Segmentation")

    st.write(
        "Customers are grouped into different segments "
        "using the K-Means clustering algorithm."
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

        total_customers = len(customer_df)

        for segment, count in segment_counts.items():

            percentage = count / total_customers * 100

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


# --------------------------------------------------
# PRODUCT RECOMMENDATIONS PAGE
# --------------------------------------------------

elif page == "Product Recommendations":

    st.title("🛍️ Product Recommendations")

    st.write(
        "Find products that customers frequently purchase together "
        "using the Apriori association rule algorithm."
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
                    use_container_width=True
                )


# --------------------------------------------------
# BUSINESS INSIGHTS PAGE
# --------------------------------------------------

elif page == "Business Insights":

    st.title("💡 Business Insights")

    st.write(
        "Important business findings generated from the sales dataset."
    )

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

    col1.metric("Total Revenue", f"£{total_revenue:,.2f}")

    col2.metric("Average Order Value", f"£{average_order_value:,.2f}")

    st.markdown("---")

    st.subheader("Important Business Findings")

    st.write("🏆 **Top-Selling Product:**", top_product)

    st.write("🌍 **Highest Revenue Country:**", top_country)

    st.write("📅 **Best Revenue Month:**", best_month)

    st.markdown("---")

    st.subheader("Business Recommendations")

    st.write("""
    1. Focus on promoting the best-selling products.
    2. Provide special offers to at-risk customers.
    3. Reward loyal customers with discounts and loyalty programs.
    4. Use product recommendations to increase cross-selling.
    5. Focus marketing campaigns on high-revenue countries.
    6. Analyse monthly sales trends to improve business planning.
    """)


# --------------------------------------------------
# DOWNLOAD REPORTS PAGE
# --------------------------------------------------

elif page == "Download Reports":

    st.title("📥 Download Reports")

    st.write("Download the project datasets as CSV reports.")

    st.markdown("---")

    st.subheader("Sales Dataset")

    st.download_button(
        label="Download Sales Dataset",
        data=sales_df.to_csv(index=False).encode("utf-8"),
        file_name="final_business_dataset.csv",
        mime="text/csv"
    )

    st.markdown("---")

    st.subheader("Customer Segmentation Report")

    st.download_button(
        label="Download Customer Segments",
        data=customer_df.to_csv(index=False).encode("utf-8"),
        file_name="customer_segments.csv",
        mime="text/csv"
    )

    st.markdown("---")

    st.subheader("Product Recommendation Report")

    st.download_button(
        label="Download Product Recommendations",
        data=recommendation_df.to_csv(index=False).encode("utf-8"),
        file_name="product_recommendations.csv",
        mime="text/csv"
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown("---")

st.markdown("""
<div style="
    text-align: center;
    color: #556B2F;
    font-weight: bold;
    padding: 10px;
">
    Business Recommendation System | Machine Learning Project
</div>
""", unsafe_allow_html=True)
