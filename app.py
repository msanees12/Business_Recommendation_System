import streamlit as st
import pandas as pd
import numpy as np
import io
import zipfile

from pathlib import Path
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
from mlxtend.frequent_patterns import apriori, association_rules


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
# CUSTOM CSS
# ==========================================

st.markdown("""
<style>
    .main-title {
        font-size: 36px;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
    }

    .sub-title {
        font-size: 18px;
        text-align: center;
        color: gray;
    }

    [data-testid="stMetric"] {
        background-color: rgba(128,128,128,0.08);
        padding: 15px;
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)


# ==========================================
# HEADER
# ==========================================

st.markdown(
    '<div class="main-title">📊 Data to Decision</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">'
    'The Power of Machine Learning in Business Recommendations'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# ==========================================
# DATASET LOADING
# ==========================================

@st.cache_data
def load_dataset():

    possible_files = [
        "data/OnlineRetail.csv",
        "data/online_retail.csv",
        "dataset/OnlineRetail.csv",
        "dataset/online_retail.csv",
        "datasets/OnlineRetail.csv",
        "datasets/online_retail.csv",
        "OnlineRetail.csv",
        "online_retail.csv",
        "data/OnlineRetail.xlsx",
        "dataset/OnlineRetail.xlsx",
        "OnlineRetail.xlsx"
    ]

    for file_path in possible_files:

        path = Path(file_path)

        if path.exists():

            if path.suffix.lower() == ".csv":

                try:
                    return pd.read_csv(path, encoding="utf-8")
                except UnicodeDecodeError:
                    return pd.read_csv(path, encoding="latin1")

            elif path.suffix.lower() == ".xlsx":

                return pd.read_excel(path)

    return None


# ==========================================
# DATA CLEANING
# ==========================================

def clean_data(df):

    df = df.copy()

    df.columns = df.columns.str.strip()

    required_columns = [
        "InvoiceNo",
        "StockCode",
        "Description",
        "Quantity",
        "InvoiceDate",
        "UnitPrice",
        "CustomerID",
        "Country"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns: {', '.join(missing_columns)}"
        )

    df = df.dropna(subset=[
        "InvoiceNo",
        "Description",
        "Country"
    ])

    df["InvoiceNo"] = df["InvoiceNo"].astype(str)

    df["StockCode"] = df["StockCode"].astype(str)

    df["Description"] = (
        df["Description"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    df["Country"] = (
        df["Country"]
        .astype(str)
        .str.strip()
    )

    df["Quantity"] = pd.to_numeric(
        df["Quantity"],
        errors="coerce"
    )

    df["UnitPrice"] = pd.to_numeric(
        df["UnitPrice"],
        errors="coerce"
    )

    df["CustomerID"] = pd.to_numeric(
        df["CustomerID"],
        errors="coerce"
    )

    df["InvoiceDate"] = pd.to_datetime(
        df["InvoiceDate"],
        errors="coerce",
        format="mixed"
    )

    df = df.dropna(subset=[
        "Quantity",
        "UnitPrice",
        "InvoiceDate"
    ])

    df = df[
        (df["Quantity"] > 0) &
        (df["UnitPrice"] > 0)
    ]

    df = df[
        ~df["InvoiceNo"].str.upper().str.startswith("C")
    ]

    df = df[df["Description"] != ""]

    df["TotalAmount"] = (
        df["Quantity"] * df["UnitPrice"]
    )

    return df.reset_index(drop=True)


# ==========================================
# READ UPLOADED DATA
# ==========================================

def read_uploaded_file(uploaded_file):

    if uploaded_file.name.lower().endswith(".csv"):

        try:
            return pd.read_csv(
                uploaded_file,
                encoding="utf-8"
            )

        except UnicodeDecodeError:

            uploaded_file.seek(0)

            return pd.read_csv(
                uploaded_file,
                encoding="latin1"
            )

    elif uploaded_file.name.lower().endswith(".xlsx"):

        return pd.read_excel(uploaded_file)

    return None


# ==========================================
# CUSTOMER SEGMENTATION
# ==========================================

@st.cache_data
def customer_segmentation(df, number_of_clusters=3):

    customer_df = df.dropna(
        subset=["CustomerID"]
    ).copy()

    if customer_df.empty:
        return pd.DataFrame()

    reference_date = (
        customer_df["InvoiceDate"].max()
        + pd.Timedelta(days=1)
    )

    rfm = customer_df.groupby("CustomerID").agg(
        Recency=(
            "InvoiceDate",
            lambda x: (reference_date - x.max()).days
        ),
        Frequency=("InvoiceNo", "nunique"),
        Monetary=("TotalAmount", "sum")
    ).reset_index()

    features = [
        "Recency",
        "Frequency",
        "Monetary"
    ]

    if len(rfm) < number_of_clusters:
        return pd.DataFrame()

    scaler = StandardScaler()

    scaled_data = scaler.fit_transform(
        rfm[features]
    )

    model = KMeans(
        n_clusters=number_of_clusters,
        random_state=42,
        n_init=10
    )

    rfm["Cluster"] = model.fit_predict(
        scaled_data
    )

    return rfm


# ==========================================
# PRODUCT RECOMMENDATION FUNCTION
# ==========================================

def recommend_products(df, selected_product, top_n=10):

    selected_invoices = df.loc[
        df["Description"] == selected_product,
        "InvoiceNo"
    ].unique()

    total_invoices = len(selected_invoices)

    if total_invoices == 0:
        return pd.DataFrame()

    related_data = df[
        df["InvoiceNo"].isin(selected_invoices)
    ]

    related_data = related_data[
        related_data["Description"] != selected_product
    ]

    recommendations = (
        related_data.groupby("Description")
        .agg(
            Co_Purchase_Count=("InvoiceNo", "nunique"),
            Total_Quantity=("Quantity", "sum"),
            Average_Price=("UnitPrice", "mean")
        )
        .reset_index()
    )

    recommendations["Confidence_Percent"] = (
        recommendations["Co_Purchase_Count"]
        / total_invoices
    ) * 100

    recommendations["Confidence_Percent"] = (
        recommendations["Confidence_Percent"].round(2)
    )

    recommendations["Average_Price"] = (
        recommendations["Average_Price"].round(2)
    )

    recommendations = recommendations.sort_values(
        "Co_Purchase_Count",
        ascending=False
    )

    return recommendations.head(top_n)


# ==========================================
# APRIORI ASSOCIATION RULES
# ==========================================

@st.cache_data
def generate_apriori_rules(df, min_support, min_confidence):

    basket = pd.crosstab(
        df["InvoiceNo"],
        df["Description"]
    )

    basket = basket > 0

    frequent_items = apriori(
        basket,
        min_support=min_support,
        use_colnames=True,
        max_len=2
    )

    if frequent_items.empty:
        return pd.DataFrame()

    if not frequent_items["itemsets"].apply(
        lambda x: len(x) >= 2
    ).any():
        return pd.DataFrame()

    rules = association_rules(
        frequent_items,
        metric="confidence",
        min_threshold=min_confidence
    )

    if rules.empty:
        return pd.DataFrame()

    rules["Antecedents"] = rules["antecedents"].apply(
        lambda x: ", ".join(sorted(x))
    )

    rules["Consequents"] = rules["consequents"].apply(
        lambda x: ", ".join(sorted(x))
    )

    result = rules[[
        "Antecedents",
        "Consequents",
        "support",
        "confidence",
        "lift"
    ]].copy()

    result = result.sort_values(
        "lift",
        ascending=False
    )

    return result.reset_index(drop=True)


# ==========================================
# SALES PREDICTION
# ==========================================

def sales_prediction(df):

    sales = df.copy()

    sales["Month"] = sales["InvoiceDate"].dt.month

    sales["Day"] = sales["InvoiceDate"].dt.day

    sales["DayOfWeek"] = (
        sales["InvoiceDate"].dt.dayofweek
    )

    features = [
        "Quantity",
        "UnitPrice",
        "Month",
        "Day",
        "DayOfWeek"
    ]

    X = sales[features]

    y = sales["TotalAmount"]

    if len(X) < 20:
        return None

    X_train, X_test, y_train, y_test = (
        train_test_split(
            X,
            y,
            test_size=0.2,
            random_state=42
        )
    )

    model = RandomForestRegressor(
        n_estimators=50,
        max_depth=12,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    mae = mean_absolute_error(
        y_test,
        predictions
    )

    r2 = r2_score(
        y_test,
        predictions
    )

    return {
        "model": model,
        "MAE": mae,
        "R2": r2
    }


# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.title("📊 Navigation")

page = st.sidebar.radio(
    "Select a page",
    [
        "Home",
        "Dataset Overview",
        "Business Dashboard",
        "Product Recommendations",
        "Customer Segmentation",
        "Sales Prediction",
        "Apriori Association Rules",
        "Real-Time Business Analyzer",
        "Download Reports"
    ]
)

st.sidebar.divider()

st.sidebar.subheader("Dataset Upload")

uploaded_file = st.sidebar.file_uploader(
    "Upload business dataset",
    type=["csv", "xlsx"]
)


# ==========================================
# DATASET SELECTION
# ==========================================

if uploaded_file is not None:

    try:

        raw_df = read_uploaded_file(uploaded_file)

        sales_df = clean_data(raw_df)

        st.sidebar.success("Uploaded dataset loaded")

    except Exception as e:

        st.error(f"Dataset error: {e}")

        st.stop()

else:

    raw_df = load_dataset()

    if raw_df is not None:

        try:

            sales_df = clean_data(raw_df)

            st.sidebar.success("Default dataset loaded")

        except Exception as e:

            st.error(f"Dataset error: {e}")

            st.stop()

    else:

        st.info(
            "Please upload a CSV or Excel dataset "
            "from the sidebar to start."
        )

        st.stop()


if sales_df.empty:

    st.warning("No valid records found in the dataset.")

    st.stop()


# ==========================================
# COUNTRY FILTER
# ==========================================

countries = sorted(
    sales_df["Country"].unique().tolist()
)

st.sidebar.divider()

selected_country = st.sidebar.selectbox(
    "Select Country",
    ["All Countries"] + countries
)

if selected_country == "All Countries":

    filtered_df = sales_df.copy()

else:

    filtered_df = sales_df[
        sales_df["Country"] == selected_country
    ].copy()


# ==========================================
# HOME PAGE
# ==========================================

if page == "Home":

    st.header("Welcome to the Business Recommendation System")

    st.write("""
    This machine learning application transforms
    business transaction data into useful business
    insights and recommendations.

    The system helps businesses understand customer
    purchasing behaviour, identify frequently purchased
    products, segment customers and analyse sales.
    """)

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Transactions",
        filtered_df["InvoiceNo"].nunique()
    )

    col2.metric(
        "Total Products",
        filtered_df["Description"].nunique()
    )

    col3.metric(
        "Total Countries",
        filtered_df["Country"].nunique()
    )

    st.subheader("Project Objectives")

    st.markdown("""
    - Analyse business transaction data.
    - Generate product recommendations.
    - Identify customer segments.
    - Predict transaction sales amounts.
    - Discover association rules.
    - Analyse uploaded business data.
    - Support business decision-making.
    """)

    st.subheader("Machine Learning Algorithms")

    st.table(pd.DataFrame({
        "Algorithm": [
            "K-Means",
            "Random Forest",
            "Apriori"
        ],
        "Purpose": [
            "Customer segmentation",
            "Sales amount prediction",
            "Market basket analysis"
        ]
    }))


# ==========================================
# DATASET OVERVIEW
# ==========================================

elif page == "Dataset Overview":

    st.header("📁 Dataset Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Rows", len(filtered_df))

    col2.metric(
        "Total Columns",
        len(filtered_df.columns)
    )

    col3.metric(
        "Unique Customers",
        filtered_df["CustomerID"].nunique()
    )

    st.subheader("Dataset Preview")

    st.dataframe(
        filtered_df.head(100),
        use_container_width=True
    )

    st.subheader("Dataset Information")

    info = pd.DataFrame({
        "Column": filtered_df.columns,
        "Data Type": filtered_df.dtypes.astype(str).values,
        "Missing Values": filtered_df.isnull().sum().values
    })

    st.dataframe(
        info,
        use_container_width=True
    )

    st.subheader("Statistical Summary")

    st.dataframe(
        filtered_df.describe(),
        use_container_width=True
    )


# ==========================================
# BUSINESS DASHBOARD
# ==========================================

elif page == "Business Dashboard":

    st.header("📈 Business Dashboard")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Sales",
        f"{filtered_df['TotalAmount'].sum():,.2f}"
    )

    col2.metric(
        "Total Orders",
        filtered_df["InvoiceNo"].nunique()
    )

    col3.metric(
        "Total Quantity",
        f"{filtered_df['Quantity'].sum():,}"
    )

    col4.metric(
        "Total Customers",
        filtered_df["CustomerID"].nunique()
    )

    st.subheader("Monthly Sales Trend")

    monthly_sales = filtered_df.copy()

    monthly_sales["Month"] = (
        monthly_sales["InvoiceDate"]
        .dt.to_period("M")
        .astype(str)
    )

    monthly_sales = (
        monthly_sales.groupby("Month")["TotalAmount"]
        .sum()
        .reset_index()
    )

    st.line_chart(
        monthly_sales.set_index("Month")
    )

    st.subheader("Top 10 Products by Sales")

    top_products = (
        filtered_df.groupby("Description")["TotalAmount"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
    )

    st.bar_chart(top_products)

    st.subheader("Country-wise Sales")

    country_sales = (
        filtered_df.groupby("Country")["TotalAmount"]
        .sum()
        .sort_values(ascending=False)
    )

    st.bar_chart(country_sales)

    st.subheader("Top Selling Products")

    top_quantity = (
        filtered_df.groupby("Description")["Quantity"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .reset_index()
    )

    st.dataframe(
        top_quantity,
        use_container_width=True
    )


# ==========================================
# PRODUCT RECOMMENDATIONS
# ==========================================

elif page == "Product Recommendations":

    st.header("🛒 Product Recommendations")

    st.write("""
    Select a country from the sidebar and choose
    a product to discover other products that are
    frequently purchased together.
    """)

    products = sorted(
        filtered_df["Description"].unique().tolist()
    )

    selected_product = st.selectbox(
        "Select a Product",
        products
    )

    top_n = st.slider(
        "Number of Recommendations",
        min_value=1,
        max_value=20,
        value=10
    )

    if st.button("Generate Recommendations"):

        with st.spinner("Generating recommendations..."):

            recommendation_df = recommend_products(
                filtered_df,
                selected_product,
                top_n
            )

        if recommendation_df.empty:

            st.warning(
                "No related products found."
            )

        else:

            st.success("Recommendations generated successfully!")

            st.subheader(
                f"Recommended products for {selected_product}"
            )

            st.dataframe(
                recommendation_df,
                use_container_width=True
            )

            st.subheader("Co-purchase Frequency")

            st.bar_chart(
                recommendation_df.set_index(
                    "Description"
                )["Co_Purchase_Count"]
            )

            st.download_button(
                "Download Recommendations",
                data=recommendation_df.to_csv(index=False),
                file_name="product_recommendations.csv",
                mime="text/csv"
            )


# ==========================================
# CUSTOMER SEGMENTATION PAGE
# ==========================================

elif page == "Customer Segmentation":

    st.header("👥 Customer Segmentation")

    st.write(
        "Customers are grouped using the K-Means "
        "clustering algorithm and RFM features."
    )

    number_of_clusters = st.slider(
        "Number of Clusters",
        2,
        8,
        3
    )

    if st.button("Run Customer Segmentation"):

        with st.spinner("Clustering customers..."):

            customer_df = customer_segmentation(
                filtered_df,
                number_of_clusters
            )

        if customer_df.empty:

            st.warning(
                "Not enough customer records."
            )

        else:

            st.success("Customer segmentation completed!")

            st.dataframe(
                customer_df,
                use_container_width=True
            )

            st.subheader("Customer Distribution")

            cluster_counts = (
                customer_df["Cluster"]
                .value_counts()
                .sort_index()
            )

            st.bar_chart(cluster_counts)

            st.subheader("Cluster Summary")

            summary = customer_df.groupby(
                "Cluster"
            )[[
                "Recency",
                "Frequency",
                "Monetary"
            ]].mean()

            st.dataframe(summary)

            st.download_button(
                "Download Customer Segments",
                data=customer_df.to_csv(index=False),
                file_name="customer_segments.csv",
                mime="text/csv"
            )


# ==========================================
# SALES PREDICTION PAGE
# ==========================================

elif page == "Sales Prediction":

    st.header("🤖 Random Forest Sales Prediction")

    st.write("""
    Train a Random Forest model to estimate
    transaction amounts using quantity, unit price
    and transaction date.
    """)

    if st.button("Train Prediction Model"):

        with st.spinner("Training model..."):

            result = sales_prediction(filtered_df)

        if result is None:

            st.warning("Not enough data for training.")

        else:

            st.success("Model training completed!")

            col1, col2 = st.columns(2)

            col1.metric(
                "Mean Absolute Error",
                f"{result['MAE']:.2f}"
            )

            col2.metric(
                "R² Score",
                f"{result['R2']:.4f}"
            )

            st.session_state["rf_model"] = result["model"]

    st.subheader("Predict Transaction Amount")

    quantity = st.number_input(
        "Quantity",
        min_value=1,
        value=1
    )

    unit_price = st.number_input(
        "Unit Price",
        min_value=0.01,
        value=10.0
    )

    prediction_date = st.date_input(
        "Transaction Date"
    )

    if st.button("Predict Sales"):

        if "rf_model" not in st.session_state:

            st.warning("Train the model first.")

        else:

            input_data = pd.DataFrame({
                "Quantity": [quantity],
                "UnitPrice": [unit_price],
                "Month": [prediction_date.month],
                "Day": [prediction_date.day],
                "DayOfWeek": [prediction_date.weekday()]
            })

            prediction = st.session_state[
                "rf_model"
            ].predict(input_data)[0]

            st.metric(
                "Predicted Transaction Amount",
                f"{prediction:,.2f}"
            )

            st.caption(
                "Actual transaction amount is quantity "
                "multiplied by unit price."
            )


# ==========================================
# APRIORI ASSOCIATION RULES PAGE
# ==========================================

elif page == "Apriori Association Rules":

    st.header("🔗 Apriori Association Rules")

    st.write("""
    Apriori identifies products that frequently
    occur together in customer transactions.
    """)

    min_support = st.number_input(
        "Minimum Support",
        min_value=0.001,
        max_value=1.0,
        value=0.02,
        step=0.01,
        format="%.3f"
    )

    min_confidence = st.slider(
        "Minimum Confidence",
        min_value=0.01,
        max_value=1.0,
        value=0.2,
        step=0.01
    )

    if st.button("Generate Association Rules"):

        with st.spinner("Running Apriori algorithm..."):

            rules_df = generate_apriori_rules(
                filtered_df,
                min_support,
                min_confidence
            )

        if rules_df.empty:

            st.warning(
                "No rules found. Try reducing "
                "minimum support or confidence."
            )

        else:

            st.success("Association rules generated!")

            st.metric(
                "Total Rules",
                len(rules_df)
            )

            st.dataframe(
                rules_df,
                use_container_width=True
            )

            st.download_button(
                "Download Association Rules",
                data=rules_df.to_csv(index=False),
                file_name="apriori_rules.csv",
                mime="text/csv"
            )


# ==========================================
# REAL-TIME BUSINESS ANALYZER
# ==========================================

elif page == "Real-Time Business Analyzer":

    st.header("⚡ Real-Time Business Analyzer")

    st.write("""
    Enter new business transaction data or
    upload a new dataset to generate business
    insights immediately.
    """)

    input_mode = st.radio(
        "Select Input Method",
        [
            "Manual Data Entry",
            "Upload Business Dataset"
        ]
    )

    if input_mode == "Manual Data Entry":

        st.subheader("Enter Transaction Details")

        country = st.selectbox(
            "Country",
            countries
        )

        country_data = sales_df[
            sales_df["Country"] == country
        ]

        product_list = sorted(
            country_data["Description"].unique()
        )

        product = st.selectbox(
            "Product Name",
            product_list
        )

        quantity = st.number_input(
            "Product Quantity",
            min_value=1,
            value=1
        )

        price = st.number_input(
            "Unit Price",
            min_value=0.01,
            value=5.0
        )

        if st.button("Analyze Business Transaction"):

            total = quantity * price

            st.success("Transaction analyzed successfully!")

            col1, col2 = st.columns(2)

            col1.metric(
                "Transaction Value",
                f"{total:,.2f}"
            )

            col2.metric(
                "Quantity",
                quantity
            )

            st.subheader("Business Recommendations")

            recommendations = recommend_products(
                country_data,
                product,
                5
            )

            if not recommendations.empty:

                st.dataframe(
                    recommendations,
                    use_container_width=True
                )

            else:

                st.info(
                    "No historical co-purchase "
                    "recommendations available."
                )

    else:

        new_file = st.file_uploader(
            "Upload New Business Data",
            type=["csv", "xlsx"],
            key="real_time_upload"
        )

        if new_file is not None:

            try:

                new_raw = read_uploaded_file(new_file)

                new_data = clean_data(new_raw)

                st.success("Business data loaded!")

                st.dataframe(
                    new_data.head(50),
                    use_container_width=True
                )

                if st.button("Analyze Uploaded Data"):

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Total Sales",
                        f"{new_data['TotalAmount'].sum():,.2f}"
                    )

                    col2.metric(
                        "Total Orders",
                        new_data["InvoiceNo"].nunique()
                    )

                    col3.metric(
                        "Total Products",
                        new_data["Description"].nunique()
                    )

                    st.subheader("Top Products")

                    top = (
                        new_data.groupby("Description")
                        ["TotalAmount"]
                        .sum()
                        .sort_values(ascending=False)
                        .head(10)
                    )

                    st.bar_chart(top)

            except Exception as e:

                st.error(f"Analysis error: {e}")


# ==========================================
# DOWNLOAD REPORTS
# ==========================================

elif page == "Download Reports":

    st.header("📥 Download Reports")

    st.write(
        "Download the cleaned business dataset "
        "and summary report."
    )

    sales_report = filtered_df.copy()

    summary_report = pd.DataFrame({
        "Evaluation Metric": [
            "Total Sales",
            "Total Orders",
            "Total Products",
            "Total Customers",
            "Total Quantity"
        ],
        "Result": [
            sales_report["TotalAmount"].sum(),
            sales_report["InvoiceNo"].nunique(),
            sales_report["Description"].nunique(),
            sales_report["CustomerID"].nunique(),
            sales_report["Quantity"].sum()
        ]
    })

    st.subheader("Business Summary")

    st.dataframe(
        summary_report,
        use_container_width=True
    )

    st.download_button(
        "Download Cleaned Dataset",
        data=sales_report.to_csv(index=False),
        file_name="cleaned_sales_data.csv",
        mime="text/csv"
    )

    st.download_button(
        "Download Business Summary",
        data=summary_report.to_csv(index=False),
        file_name="business_summary.csv",
        mime="text/csv"
    )

    if st.button("Prepare ZIP Report"):

        buffer = io.BytesIO()

        with zipfile.ZipFile(
            buffer,
            "w",
            zipfile.ZIP_DEFLATED
        ) as zip_file:

            zip_file.writestr(
                "cleaned_sales_data.csv",
                sales_report.to_csv(index=False)
            )

            zip_file.writestr(
                "business_summary.csv",
                summary_report.to_csv(index=False)
            )

        buffer.seek(0)

        st.download_button(
            "Download ZIP Report",
            data=buffer,
            file_name="business_reports.zip",
            mime="application/zip"
        )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "Data to Decision | "
    "Machine Learning Business Recommendation System"
)
