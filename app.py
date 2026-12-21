import streamlit as st
import pandas as pd
from pathlib import Path
import hashlib
import hmac
import io
import zipfile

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

# ==========================================
# PDF REPORT GENERATOR
# ==========================================

def build_analysis_pdf(data, product_sales, segment_report, rules_report, score):
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
    from reportlab.graphics.shapes import Drawing, Rect, String
    from xml.sax.saxutils import escape

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40,
                            topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    story = []

    def paragraph(value, style="BodyText"):
        return Paragraph(escape(str(value)), styles[style])

    def table(rows, widths=None):
        cells = [[paragraph(cell) for cell in row] for row in rows]
        t = Table(cells, colWidths=widths, repeatRows=1, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCEAF7")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
        ]))
        return t

    revenue = float(data["Revenue"].sum())
    units = float(data["Quantity"].sum())
    story.append(paragraph("Business Analysis Report", "Title"))
    story.append(paragraph("Real-Time Data Analyzer | Machine Learning Project"))
    story.append(Spacer(1, 12))
    story.append(paragraph("Business Summary", "Heading2"))
    story.append(table([
        ["Metric", "Value"],
        ["Total revenue (GBP)", f"£{revenue:,.2f}"],
        ["Total units", f"{units:,.0f}"],
        ["Unique products", str(data["Description"].nunique())],
        ["Silhouette score", f"{score:.3f}" if score is not None else "Unavailable"],
    ], [250, 230]))
    story.append(Spacer(1, 12))
    story.append(paragraph("Top Products by Revenue", "Heading2"))
    top = product_sales.sort_values(ascending=False).head(8)
    if not top.empty:
        # A compact bar chart, using positive revenue for bar lengths.
        chart = Drawing(480, 26 * len(top) + 15)
        maximum = max(float(top.max()), 0)
        for i, (name, value) in enumerate(top.items()):
            y = 26 * (len(top) - i - 1) + 5
            label = str(name)
            if len(label) > 27:
                label = label[:24] + "..."
            chart.add(String(0, y + 5, label, fontSize=8))
            width = 220 * max(float(value), 0) / maximum if maximum else 0
            chart.add(Rect(160, y, width, 14, fillColor=colors.HexColor("#1769AA"), strokeColor=None))
            chart.add(String(385, y + 4, f"£{value:,.2f}", fontSize=8))
        story.append(chart)
    else:
        story.append(paragraph("No product sales available."))
    story.append(paragraph("Business Insights", "Heading2"))
    if not top.empty:
        story.append(paragraph(f"Highest revenue product: {top.index[0]}"))
    story.append(paragraph("Review high-revenue products for promotion and use association rules for cross-selling."))
    story.append(paragraph("Customer Segmentation (K-Means)", "Heading2"))
    if segment_report is not None and "Cluster" in segment_report:
        counts = segment_report["Cluster"].value_counts().sort_index()
        story.append(table([["Cluster", "Customers"]] + [[str(k), str(v)] for k, v in counts.items()], [240, 240]))
        story.append(paragraph("Cluster numbers are labels, not customer rankings. Silhouette score measures clustering quality, not accuracy."))
    else:
        story.append(paragraph("Segmentation unavailable for this dataset."))
    story.append(paragraph("Product Recommendations (Apriori)", "Heading2"))
    if rules_report is not None and not rules_report.empty:
        rows = [["Product", "Recommended product", "Confidence", "Lift"]]
        for _, r in rules_report.head(10).iterrows():
            rows.append([r["Product"], r["Recommended_Product"],
                         f'{r["Confidence (%)"]:.1f}%', f'{r["Lift"]:.2f}'])
        story.append(table(rows, [150, 150, 90, 90]))
        story.append(paragraph("Top 10 rules by lift. Confidence and lift describe associations, not prediction accuracy."))
    else:
        story.append(paragraph("No qualifying recommendation rules available."))
    doc.build(story)
    return buffer.getvalue()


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

    # Keep the analyzed data across Streamlit reruns (e.g. ML and download clicks).
    if st.session_state.get("analyzer_mode") != mode:
        st.session_state.analyzer_mode = mode
        st.session_state.pop("analyzer_data", None)
        st.session_state.pop("analyzer_ml_run", None)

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
        st.session_state.analyzer_data = prepare_sales_data(new_df)
        st.session_state.analyzer_ml_run = False

    new_df = st.session_state.get("analyzer_data")
    if new_df is not None:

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

        st.subheader("Download Business Summary PDF")
        st.caption("For a PDF with machine learning results, run Machine Learning Analysis below.")
        try:
            summary_pdf = build_analysis_pdf(new_df, product_sales, None, None, None)
            st.download_button(
                "Download Business Summary PDF", summary_pdf,
                file_name="business_summary.pdf", mime="application/pdf",
                key="summary_pdf_download"
            )
        except ModuleNotFoundError:
            st.warning("Install reportlab to enable PDF downloads.")

        st.markdown("---")
        st.subheader("Machine Learning Analysis")
        if st.button("Run Machine Learning Analysis"):
            st.session_state.analyzer_ml_run = True

        if st.session_state.get("analyzer_ml_run", False):
            segment_report = None
            rules_report = None
            score = None
            import numpy as np
            if all(c in new_df.columns for c in ["CustomerID", "InvoiceNo", "InvoiceDate"]):
                from sklearn.cluster import KMeans
                from sklearn.preprocessing import StandardScaler
                from sklearn.metrics import silhouette_score
                d = new_df.copy()
                d["InvoiceDate"] = pd.to_datetime(d["InvoiceDate"], errors="coerce", format="mixed")
                d = d.dropna(subset=["CustomerID", "InvoiceNo", "InvoiceDate"])
                d = d[(d["Quantity"] > 0) & (d["Revenue"] > 0)]
                if len(d):
                    r = d.groupby("CustomerID").agg(LastPurchase=("InvoiceDate", "max"), Frequency=("InvoiceNo", "nunique"), Monetary=("Revenue", "sum"))
                    r["Recency"] = (d["InvoiceDate"].max() + pd.Timedelta(days=1) - r["LastPurchase"]).dt.days
                    if len(r) >= 3:
                        x = StandardScaler().fit_transform(np.log1p(r[["Recency", "Frequency", "Monetary"]]))
                        k = min(4, len(r)-1, len(np.unique(x, axis=0)))
                        if k >= 2:
                            labels = KMeans(n_clusters=k, random_state=42, n_init=10).fit_predict(x)
                            r["Cluster"] = labels
                            segment_report = r.reset_index().copy()
                            st.write("Customer segmentation (K-Means)")
                            st.dataframe(r.reset_index())
                            try:
                                score = silhouette_score(x, labels, sample_size=min(1000, len(r)), random_state=42)
                                st.metric("Silhouette score", f"{score:.3f}")
                                st.caption("Higher is generally better; this is not accuracy.")
                            except ValueError:
                                st.info("Silhouette score unavailable for this sample.")
                            st.download_button("Download Customer Segments", r.reset_index().to_csv(index=False).encode("utf-8"), "customer_segments_analysis.csv", "text/csv")
                        else:
                            st.info("Not enough distinct customer profiles.")
                    else:
                        st.info("At least three customers are needed for clustering.")
                else:
                    st.info("No valid dated customer records.")
            else:
                st.info("Segmentation requires CustomerID, InvoiceNo and InvoiceDate.")
            if "InvoiceNo" in new_df.columns:
                from mlxtend.frequent_patterns import apriori
                d = new_df[(new_df["Quantity"] > 0) & (new_df["Revenue"] > 0)].dropna(subset=["InvoiceNo", "Description"])
                top = d["Description"].value_counts().head(40).index
                d = d[d["Description"].isin(top)]
                invoices = d["InvoiceNo"].drop_duplicates().tail(2000)
                d = d[d["InvoiceNo"].isin(invoices)]
                if len(d):
                    basket = pd.crosstab(d["InvoiceNo"], d["Description"]).gt(0)
                    st.caption(f"Apriori uses up to 2,000 invoices and 40 popular products; {len(basket):,} baskets used.")
                    if len(basket) >= 2 and basket.shape[1] >= 2:
                        sets = apriori(basket, min_support=0.02, use_colnames=True, max_len=2)
                        supports = dict(zip(sets["itemsets"], sets["support"]))
                        rows = []
                        for items, support in supports.items():
                            if len(items) == 2:
                                a, b = tuple(items)
                                for first, second in ((a,b),(b,a)):
                                    sa = supports.get(frozenset([first]), 0)
                                    sb = supports.get(frozenset([second]), 0)
                                    if sa and sb and support / sa >= 0.1:
                                        rows.append({"Product": first, "Recommended_Product": second, "Support": support, "Confidence (%)": 100 * support / sa, "Lift": support / sa / sb})
                        if rows:
                            rules = pd.DataFrame(rows).sort_values("Lift", ascending=False)
                            rules_report = rules.copy()
                            st.write("Product recommendations (Apriori)")
                            st.dataframe(rules)
                            st.caption("Confidence and lift describe associations, not prediction accuracy.")
                            st.download_button("Download Recommendation Rules", rules.to_csv(index=False).encode("utf-8"), "recommendation_rules.csv", "text/csv")
                        else:
                            st.info("No rules meet the support and confidence thresholds.")
                    else:
                        st.info("At least two baskets and two products are needed.")
                else:
                    st.info("No valid purchases for Apriori.")
            else:
                st.info("Apriori requires InvoiceNo.")


            st.markdown("---")
            st.subheader("Download Complete Analysis Report")
            st.write("Download a ZIP containing the business summary, analyzed data, and available machine learning results.")
            summary = pd.DataFrame([{
                "Total Revenue (GBP)": revenue,
                "Total Units": units,
                "Unique Products": products,
                "Silhouette Score": score if score is not None else "Unavailable",
                "Customer Segmentation": "Available" if segment_report is not None else "Unavailable",
                "Apriori Rules": "Available" if rules_report is not None else "Unavailable"
            }])
            report_buffer = io.BytesIO()
            with zipfile.ZipFile(report_buffer, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("business_summary.csv", summary.to_csv(index=False))
                archive.writestr("analyzed_data.csv", new_df.to_csv(index=False))
                archive.writestr("product_sales.csv", product_sales.rename("Revenue").reset_index().to_csv(index=False))
                if segment_report is not None:
                    archive.writestr("customer_segments.csv", segment_report.to_csv(index=False))
                if rules_report is not None:
                    archive.writestr("recommendation_rules.csv", rules_report.to_csv(index=False))
            st.download_button(
                "Download Complete Analysis Report (ZIP)",
                report_buffer.getvalue(),
                file_name="complete_business_analysis.zip",
                mime="application/zip"
            )

            st.subheader("Download PDF Analysis Report")
            try:
                pdf_data = build_analysis_pdf(new_df, product_sales, segment_report, rules_report, score)
                st.download_button("Download Analysis Report (PDF)", pdf_data,
                                   file_name="business_analysis_report.pdf", mime="application/pdf")
            except ModuleNotFoundError:
                st.warning("PDF export requires reportlab. Add reportlab to requirements.txt and redeploy.")

# ==========================================
# FOOTER
# ==========================================

st.markdown("---")

st.markdown(
    "Business Recommendation System | "
    "Machine Learning Project"
)
