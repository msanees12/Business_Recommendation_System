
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
# MODERN BLUE AND WHITE THEME
# --------------------------------------------------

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
    box-shadow: 0 2px 8px rgba(18, 59, 102, 0.05);
}
.stButton > button, .stDownloadButton > button {
    background: #1769AA;
    color: white !important;
    border: 1px solid #1769AA;
    border-radius: 8px;
    font-weight: 600;
}
.stButton > button:hover, .stDownloadButton > button:hover {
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
[data-testid="stDataFrame"] {
    background: #FFFFFF;
}
[data-testid="stAlert"] {
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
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
    """Return the user's role when credentials are valid; otherwise None."""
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

st.sidebar.markdown(f"**Signed in:** {st.session_state.username}")
st.sidebar.caption(f"Role: {st.session_state.role.title()}")

if st.sidebar.button("Log out", use_container_width=True):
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
        color: #123B66;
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
# REAL-TIME DATA ANALYZER PAGE
# --------------------------------------------------

elif page == "🚀 Real-Time Data Analyzer":

    st.title("🚀 Real-Time Data Analyzer")
    st.write("Upload a new business dataset or enter records manually to analyze them immediately.")

    st.info("This page analyzes the data you provide here. It does not overwrite your original project datasets.")

    input_method = st.radio(
        "Choose how you want to provide data",
        ["Upload CSV / Excel file", "Enter data manually"],
        horizontal=True
    )

    realtime_df = None

    if input_method == "Upload CSV / Excel file":
        uploaded_file = st.file_uploader(
            "Upload your business dataset",
            type=["csv", "xlsx", "xls"]
        )

        if uploaded_file is not None:
            try:
                if uploaded_file.name.lower().endswith(".csv"):
                    realtime_df = pd.read_csv(uploaded_file)
                else:
                    realtime_df = pd.read_excel(uploaded_file)
                st.success("Your file was uploaded successfully.")
            except Exception as e:
                st.error("Unable to read this file. For Excel files, make sure openpyxl is installed.")
                st.code(str(e))

    else:
        st.subheader("Add business records manually")
        st.caption("Enter one or more sales records. Use the same currency for every unit price.")

        with st.form("manual_business_data_form"):
            manual_rows = st.number_input(
                "Number of records to enter", min_value=1, max_value=100,
                value=1, step=1
            )
            manual_records = []
            for row_number in range(int(manual_rows)):
                st.markdown(f"**Record {row_number + 1}**")
                c1, c2, c3 = st.columns(3)
                invoice_no = c1.text_input("Invoice Number", value=f"INV-{row_number + 1}", key=f"rt_invoice_{row_number}")
                product = c2.text_input("Product Name", value="Product A" if row_number == 0 else "", key=f"rt_product_{row_number}")
                quantity = c3.number_input("Quantity", min_value=1, value=1, step=1, key=f"rt_qty_{row_number}")
                c4, c5, c6 = st.columns(3)
                unit_price = c4.number_input("Unit Price", min_value=0.0, value=10.0, step=1.0, key=f"rt_price_{row_number}")
                customer_id = c5.text_input("Customer ID", value=f"CUST-{row_number + 1}", key=f"rt_customer_{row_number}")
                country = c6.text_input("Country", value="India", key=f"rt_country_{row_number}")
                invoice_date = st.date_input("Invoice Date", key=f"rt_date_{row_number}")
                manual_records.append({
                    "InvoiceNo": invoice_no,
                    "Description": product,
                    "Quantity": quantity,
                    "UnitPrice": unit_price,
                    "CustomerID": customer_id,
                    "Country": country,
                    "InvoiceDate": invoice_date
                })
                st.markdown("---")
            manual_submitted = st.form_submit_button("Analyze Manual Data", use_container_width=True)

        if manual_submitted:
            realtime_df = pd.DataFrame(manual_records)

    if realtime_df is not None:
        if realtime_df.empty:
            st.warning("The uploaded dataset has no records.")
        else:
            st.subheader("Data Preview")
            st.dataframe(realtime_df.head(20), use_container_width=True)
            st.write(f"**Total records:** {len(realtime_df):,}  |  **Total columns:** {len(realtime_df.columns)}")

            analysis_df = realtime_df.copy()

            # Standardize common column names from uploaded business files.
            aliases = {
                "invoice": "InvoiceNo", "invoice_no": "InvoiceNo", "order_id": "InvoiceNo",
                "product": "Description", "product_name": "Description", "item": "Description",
                "customer": "CustomerID", "customer_id": "CustomerID",
                "price": "UnitPrice", "unit_price": "UnitPrice",
                "date": "InvoiceDate", "order_date": "InvoiceDate",
                "country_name": "Country"
            }
            rename_map = {}
            for column in analysis_df.columns:
                normalized = str(column).strip().lower().replace(" ", "_").replace("-", "_")
                if normalized in aliases:
                    rename_map[column] = aliases[normalized]
            analysis_df = analysis_df.rename(columns=rename_map)

            if "Quantity" in analysis_df.columns:
                analysis_df["Quantity"] = pd.to_numeric(analysis_df["Quantity"], errors="coerce")
            if "UnitPrice" in analysis_df.columns:
                analysis_df["UnitPrice"] = pd.to_numeric(analysis_df["UnitPrice"], errors="coerce")
            if "Revenue" not in analysis_df.columns and {"Quantity", "UnitPrice"}.issubset(analysis_df.columns):
                analysis_df["Revenue"] = analysis_df["Quantity"] * analysis_df["UnitPrice"]
            elif "Revenue" in analysis_df.columns:
                analysis_df["Revenue"] = pd.to_numeric(analysis_df["Revenue"], errors="coerce")

            st.subheader("Instant Business Analysis")
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Records", f"{len(analysis_df):,}")
            if "Revenue" in analysis_df.columns:
                k2.metric("Total Revenue", f"{analysis_df['Revenue'].sum(skipna=True):,.2f}")
            else:
                k2.metric("Total Revenue", "Not available")
            if "InvoiceNo" in analysis_df.columns:
                k3.metric("Unique Orders", f"{analysis_df['InvoiceNo'].nunique():,}")
            else:
                k3.metric("Unique Orders", "Not available")
            if "CustomerID" in analysis_df.columns:
                k4.metric("Unique Customers", f"{analysis_df['CustomerID'].nunique():,}")
            else:
                k4.metric("Unique Customers", "Not available")

            if "Description" in analysis_df.columns:
                st.markdown("**Top products by quantity**")
                if "Quantity" in analysis_df.columns:
                    top_rt_products = analysis_df.groupby("Description")["Quantity"].sum().sort_values(ascending=False).head(10)
                    st.bar_chart(top_rt_products)
                else:
                    st.write(analysis_df["Description"].value_counts().head(10))

            st.markdown("---")
            st.subheader("Machine Learning Evaluation")
            st.caption("The metrics depend on the algorithm. Clustering and association rules do not use ordinary classification accuracy.")

            numeric_columns = analysis_df.select_dtypes(include="number").columns.tolist()
            if len(analysis_df) >= 3 and len(numeric_columns) >= 2:
                try:
                    from sklearn.cluster import KMeans
                    from sklearn.preprocessing import StandardScaler
                    from sklearn.metrics import silhouette_score
                    from sklearn.impute import SimpleImputer

                    st.markdown("**1. K-Means Customer / Record Clustering**")
                    cluster_features = analysis_df[numeric_columns].replace([float("inf"), float("-inf")], pd.NA)
                    cluster_features = cluster_features.dropna(axis=1, how="all")
                    if cluster_features.shape[1] >= 2 and len(cluster_features) >= 3:
                        cluster_features = SimpleImputer(strategy="median").fit_transform(cluster_features)
                        cluster_features = StandardScaler().fit_transform(cluster_features)
                        cluster_count = min(3, len(cluster_features) - 1)
                        labels = KMeans(n_clusters=cluster_count, random_state=42, n_init=10).fit_predict(cluster_features)
                        score = silhouette_score(cluster_features, labels) if len(set(labels)) > 1 else None
                        st.write(f"Clusters created: **{cluster_count}**")
                        if score is not None:
                            st.metric("Silhouette Score", f"{score:.3f}")
                        st.caption("Silhouette score ranges from -1 to 1; a higher value generally indicates better-separated clusters. This is not accuracy.")
                        st.write("Records in each cluster:")
                        st.dataframe(pd.Series(labels, name="Cluster").value_counts().sort_index().rename_axis("Cluster").reset_index(name="Records"), use_container_width=True)
                    else:
                        st.info("K-Means needs at least two usable numeric columns.")
                except Exception as e:
                    st.warning("K-Means could not be calculated for this dataset.")
                    st.caption(str(e))
            else:
                st.info("K-Means needs at least 3 rows and 2 numeric columns.")

            st.markdown("**2. Random Forest Classification**")
            target_candidates = [c for c in analysis_df.columns if analysis_df[c].nunique(dropna=True) >= 2 and analysis_df[c].nunique(dropna=True) <= max(20, int(len(analysis_df) * 0.5))]
            if target_candidates and len(analysis_df) >= 10:
                target_column = st.selectbox("Choose the column to predict (target)", target_candidates, key="rt_rf_target")
                if st.button("Evaluate Random Forest", key="rt_rf_run"):
                    try:
                        from sklearn.ensemble import RandomForestClassifier
                        from sklearn.model_selection import train_test_split
                        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report
                        from sklearn.preprocessing import LabelEncoder
                        from sklearn.impute import SimpleImputer

                        rf_data = analysis_df.dropna(subset=[target_column]).copy()
                        y = rf_data[target_column].astype(str)
                        X = rf_data.drop(columns=[target_column]).select_dtypes(include="number")
                        if X.shape[1] == 0:
                            st.warning("Random Forest needs at least one numeric feature column besides the target.")
                        elif y.nunique() < 2 or y.value_counts().min() < 2:
                            st.warning("Each target class needs at least two records for a reliable train/test split.")
                        else:
                            X = X.replace([float("inf"), float("-inf")], pd.NA)
                            X = SimpleImputer(strategy="median").fit_transform(X)
                            encoder = LabelEncoder()
                            y_encoded = encoder.fit_transform(y)
                            X_train, X_test, y_train, y_test = train_test_split(
                                X, y_encoded, test_size=0.25, random_state=42, stratify=y_encoded
                            )
                            model = RandomForestClassifier(n_estimators=100, random_state=42, class_weight="balanced")
                            model.fit(X_train, y_train)
                            predictions = model.predict(X_test)
                            m1, m2, m3, m4 = st.columns(4)
                            m1.metric("Accuracy", f"{accuracy_score(y_test, predictions) * 100:.2f}%")
                            m2.metric("Precision", f"{precision_score(y_test, predictions, average='weighted', zero_division=0) * 100:.2f}%")
                            m3.metric("Recall", f"{recall_score(y_test, predictions, average='weighted', zero_division=0) * 100:.2f}%")
                            m4.metric("F1 Score", f"{f1_score(y_test, predictions, average='weighted', zero_division=0) * 100:.2f}%")
                            st.text(classification_report(y_test, predictions, zero_division=0, target_names=encoder.classes_))
                            st.caption("These are hold-out test-set results, not a guarantee of future performance. A meaningful target column is required.")
                    except Exception as e:
                        st.error("Random Forest evaluation could not be completed for this data.")
                        st.code(str(e))
            else:
                st.info("Random Forest classification needs at least 10 rows and a suitable target column with multiple classes.")

            st.markdown("**3. Apriori Product Association Rules**")
            if {"InvoiceNo", "Description"}.issubset(analysis_df.columns):
                if st.button("Generate Apriori Recommendations", key="rt_apriori_run"):
                    try:
                        from mlxtend.frequent_patterns import apriori, association_rules
                        basket = analysis_df.dropna(subset=["InvoiceNo", "Description"])
                        basket = basket.groupby(["InvoiceNo", "Description"]).size().unstack(fill_value=0)
                        basket = basket.gt(0)
                        if basket.shape[0] < 2 or basket.shape[1] < 2:
                            st.warning("Apriori needs multiple orders and multiple products.")
                        else:
                            frequent = apriori(basket, min_support=0.01, use_colnames=True)
                            if frequent.empty:
                                st.info("No frequent product combinations were found at 1% support. Try a larger dataset or a lower support threshold.")
                            else:
                                rules = association_rules(frequent, metric="confidence", min_threshold=0.1)
                                if rules.empty:
                                    st.info("Frequent itemsets were found, but no association rules met the confidence threshold.")
                                else:
                                    rules = rules.sort_values(["confidence", "lift"], ascending=False).head(10).copy()
                                    rules["antecedents"] = rules["antecedents"].apply(lambda x: ", ".join(map(str, x)))
                                    rules["consequents"] = rules["consequents"].apply(lambda x: ", ".join(map(str, x)))
                                    st.dataframe(rules[["antecedents", "consequents", "support", "confidence", "lift"]], use_container_width=True)
                                    st.caption("Apriori is evaluated using support, confidence and lift—not classification accuracy.")
                    except ImportError:
                        st.warning("Apriori requires mlxtend. Install it in your project environment with: pip install mlxtend")
                    except Exception as e:
                        st.error("Apriori could not be run on this dataset.")
                        st.code(str(e))
            else:
                st.info("Apriori recommendations need columns representing order/invoice ID and product name. Accepted names include InvoiceNo and Description.")

            st.download_button(
                "Download Analyzed Data as CSV",
                data=analysis_df.to_csv(index=False).encode("utf-8"),
                file_name="realtime_analyzed_data.csv",
                mime="text/csv"
            )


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
