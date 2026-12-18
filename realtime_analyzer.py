
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os

st.set_page_config(
    page_title="Real-Time Data Analyzer",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Real-Time Data Analyzer")
st.subheader("Upload, Clean, Analyze and Generate Business Insights")

st.write(
    "An intelligent data analysis application that "
    "automatically processes different CSV and Excel datasets."
)

st.divider()

st.sidebar.title("Navigation")

page = st.sidebar.selectbox(
    "Select a Page",
    [
        "Home",
        "Dataset Overview",
        "Data Cleaning",
        "Data Analysis",
        "Visualizations",
        "Business Insights",
        "Download Reports"
    ]
)

if "data" not in st.session_state:
    st.session_state.data = None

if "cleaned_data" not in st.session_state:
    st.session_state.cleaned_data = None

if page == "Home":

    st.header("Welcome to Real-Time Data Analyzer")
    st.write("Analyze different types of business datasets automatically.")

    st.info("Upload your dataset to begin automatic data analysis.")

    st.markdown("""
    ### Application Features
    - Upload CSV and Excel datasets
    - Automatic data cleaning
    - Missing value detection
    - Duplicate record detection
    - Numerical and categorical analysis
    - Automatic graphs
    - Business recommendations
    - Download cleaned datasets and reports
    """)

    st.success("Application homepage loaded successfully!")

elif page == "Dataset Overview":

    st.header("📁 Dataset Overview")

    uploaded_file = st.file_uploader(
        "Upload your business dataset",
        type=["csv", "xlsx"],
        key="overview_upload"
    )

    if uploaded_file is not None:

        try:
            if uploaded_file.name.endswith(".csv"):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)

            st.session_state.data = df
            st.session_state.cleaned_data = None

            st.success("Dataset uploaded successfully!")

            col1, col2, col3 = st.columns(3)

            col1.metric("Total Rows", df.shape[0])
            col2.metric("Total Columns", df.shape[1])
            col3.metric("Duplicate Rows", df.duplicated().sum())

            st.subheader("Dataset Preview")
            st.dataframe(df.head(10), use_container_width=True)

            info_df = pd.DataFrame({
                "Column Name": df.columns,
                "Data Type": df.dtypes.astype(str).values,
                "Missing Values": df.isnull().sum().values,
                "Unique Values": df.nunique().values
            })

            st.subheader("Column Information")
            st.dataframe(info_df, use_container_width=True)

        except Exception as e:
            st.error(f"Unable to read dataset: {e}")

elif page == "Data Cleaning":

    st.header("🧹 Automatic Data Cleaning")

    df = st.session_state.data

    if df is None:

        st.warning(
            "Please upload your dataset first in Dataset Overview."
        )

    else:

        st.write("Original dataset:", df.shape)

        if st.session_state.cleaned_data is None:

            cleaned = df.copy()

            original_rows = len(cleaned)
            original_columns = len(cleaned.columns)
            original_missing = int(cleaned.isnull().sum().sum())
            original_duplicates = int(cleaned.duplicated().sum())

            # Remove completely empty columns
            cleaned = cleaned.dropna(axis=1, how="all")

            # Remove duplicate rows
            cleaned = cleaned.drop_duplicates()

            # Handle missing values
            for column in cleaned.columns:

                if cleaned[column].isnull().sum() == 0:
                    continue

                if pd.api.types.is_numeric_dtype(cleaned[column]):

                    median_value = cleaned[column].median()

                    if pd.notna(median_value):
                        cleaned[column] = cleaned[column].fillna(
                            median_value
                        )

                else:

                    mode_value = cleaned[column].mode()

                    if not mode_value.empty:
                        cleaned[column] = cleaned[column].fillna(
                            mode_value.iloc[0]
                        )

            st.session_state.cleaned_data = cleaned

        cleaned = st.session_state.cleaned_data

        st.success("Automatic data cleaning completed!")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Original Rows",
            len(df)
        )

        col2.metric(
            "Cleaned Rows",
            len(cleaned)
        )

        col3.metric(
            "Removed Duplicates",
            int(df.duplicated().sum())
        )

        col4, col5, col6 = st.columns(3)

        col4.metric(
            "Original Missing Values",
            int(df.isnull().sum().sum())
        )

        col5.metric(
            "Remaining Missing Values",
            int(cleaned.isnull().sum().sum())
        )

        col6.metric(
            "Removed Empty Columns",
            df.shape[1] - cleaned.shape[1]
        )

        st.subheader("Cleaned Dataset Preview")

        st.dataframe(
            cleaned.head(10),
            use_container_width=True
        )

        st.subheader("Cleaning Summary")

        summary = pd.DataFrame({
            "Metric": [
                "Original Rows",
                "Cleaned Rows",
                "Original Columns",
                "Cleaned Columns",
                "Original Missing Values",
                "Remaining Missing Values",
                "Original Duplicate Rows"
            ],
            "Value": [
                len(df),
                len(cleaned),
                df.shape[1],
                cleaned.shape[1],
                int(df.isnull().sum().sum()),
                int(cleaned.isnull().sum().sum()),
                int(df.duplicated().sum())
            ]
        })

        st.dataframe(summary, use_container_width=True)

        csv_data = cleaned.to_csv(index=False).encode("utf-8")

        st.download_button(
            "📥 Download Cleaned Dataset",
            data=csv_data,
            file_name="cleaned_dataset.csv",
            mime="text/csv"
        )

elif page == "Data Analysis":

    st.header("📊 Automatic Data Analysis")

    df = st.session_state.cleaned_data

    if df is None:
        df = st.session_state.data

    if df is None:
        st.warning("Please upload a dataset first in Dataset Overview.")

    else:

        st.success("Dataset detected! Automatic analysis started.")

        st.subheader("1. Dataset Summary")

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Records", df.shape[0])
        col2.metric("Total Columns", df.shape[1])
        col3.metric("Missing Values", int(df.isnull().sum().sum()))

        st.divider()

        st.subheader("2. Numerical Analysis")

        numeric_cols = df.select_dtypes(include=np.number).columns.tolist()

        if numeric_cols:
            numerical_summary = df[numeric_cols].describe().T
            st.dataframe(numerical_summary, use_container_width=True)
        else:
            st.info("No numerical columns detected.")

        st.divider()

        st.subheader("3. Categorical Analysis")

        categorical_cols = df.select_dtypes(
            include=["object", "category", "bool"]
        ).columns.tolist()

        if categorical_cols:

            for column in categorical_cols[:10]:

                with st.expander(f"Analysis: {column}"):

                    st.write("Unique Values:", df[column].nunique())

                    frequency = df[column].value_counts(
                        dropna=False
                    ).head(10)

                    st.dataframe(
                        frequency.rename_axis("Value").reset_index(
                            name="Count"
                        ),
                        use_container_width=True
                    )

        else:
            st.info("No categorical columns detected.")

        st.divider()

        st.subheader("4. Correlation Analysis")

        if len(numeric_cols) >= 2:
            correlation = df[numeric_cols].corr()
            st.dataframe(correlation, use_container_width=True)
        else:
            st.info("At least two numerical columns are required.")

        st.divider()

        st.subheader("5. Automatic Date Analysis")

        date_cols = []

        for column in df.columns:

            if pd.api.types.is_datetime64_any_dtype(df[column]):
                date_cols.append(column)

            elif (
                df[column].dtype == "object"
                and any(word in str(column).lower()
                        for word in ["date", "time", "year"])
            ):

                converted = pd.to_datetime(
                    df[column],
                    errors="coerce",
                    format="mixed"
                )

                if converted.notna().sum() > 0:
                    date_cols.append(column)
                    df[column] = converted

        if date_cols:

            for column in date_cols:

                valid_dates = df[column].dropna()

                if not valid_dates.empty:

                    st.write(f"Date Column: {column}")
                    st.write("Earliest Date:", valid_dates.min())
                    st.write("Latest Date:", valid_dates.max())

                    monthly = (
                        valid_dates.dt.to_period("M")
                        .value_counts()
                        .sort_index()
                    )

                    st.write("Records by Month")

                    st.dataframe(
                        monthly.rename_axis("Month").reset_index(
                            name="Records"
                        ),
                        use_container_width=True
                    )

        else:
            st.info("No date columns detected.")

        st.divider()

        st.subheader("6. Automatically Generated Insights")

        st.write(f"Dataset contains {df.shape[0]:,} records.")
        st.write(f"Dataset contains {df.shape[1]:,} columns.")

        for column in numeric_cols:

            series = df[column].dropna()

            if not series.empty:

                st.write(
                    f"**{column}:** Average = {series.mean():,.2f}, "
                    f"Minimum = {series.min():,.2f}, "
                    f"Maximum = {series.max():,.2f}"
                )

                if (series < 0).any():
                    st.warning(f"Negative values detected in {column}.")

        st.success("Automatic data analysis completed!")


elif page == "Visualizations":

    st.header("📈 Automatic Data Visualizations")

    df = st.session_state.cleaned_data

    if df is None:
        df = st.session_state.data

    if df is None:
        st.warning("Please upload a dataset first in Dataset Overview.")

    else:

        st.success("Dataset detected! Generating visualizations.")

        numeric_cols = df.select_dtypes(include=np.number).columns.tolist()

        categorical_cols = df.select_dtypes(
            include=["object", "category", "bool"]
        ).columns.tolist()

        st.subheader("1. Numerical Data Visualizations")

        if numeric_cols:

            selected_num = st.selectbox(
                "Select Numerical Column",
                numeric_cols
            )

            fig, ax = plt.subplots(figsize=(9, 4))

            ax.hist(
                df[selected_num].dropna(),
                bins=30,
                edgecolor="black"
            )

            ax.set_title(f"Distribution of {selected_num}")
            ax.set_xlabel(selected_num)
            ax.set_ylabel("Frequency")

            st.pyplot(fig)
            plt.close(fig)

        else:
            st.info("No numerical columns available.")

        st.divider()

        st.subheader("2. Categorical Data Visualizations")

        if categorical_cols:

            selected_cat = st.selectbox(
                "Select Categorical Column",
                categorical_cols
            )

            top_values = df[selected_cat].value_counts().head(10)

            fig, ax = plt.subplots(figsize=(10, 5))

            top_values.plot(
                kind="bar",
                ax=ax
            )

            ax.set_title(f"Top 10 Values in {selected_cat}")
            ax.set_xlabel(selected_cat)
            ax.set_ylabel("Count")
            plt.xticks(rotation=45, ha="right")
            fig.tight_layout()

            st.pyplot(fig)
            plt.close(fig)

        else:
            st.info("No categorical columns available.")

        st.divider()

        st.subheader("3. Correlation Heatmap")

        if len(numeric_cols) >= 2:

            correlation = df[numeric_cols].corr()

            fig, ax = plt.subplots(figsize=(9, 6))

            image = ax.imshow(
                correlation,
                cmap="coolwarm",
                aspect="auto",
                vmin=-1,
                vmax=1
            )

            ax.set_xticks(range(len(numeric_cols)))
            ax.set_yticks(range(len(numeric_cols)))

            ax.set_xticklabels(
                numeric_cols,
                rotation=45,
                ha="right"
            )

            ax.set_yticklabels(numeric_cols)

            ax.set_title("Correlation Heatmap")

            fig.colorbar(image, ax=ax)
            fig.tight_layout()

            st.pyplot(fig)
            plt.close(fig)

        else:
            st.info("At least two numerical columns are required.")

        st.divider()

        st.subheader("4. Date-Based Trend Analysis")

        date_candidates = []

        for column in df.columns:

            if (
                pd.api.types.is_datetime64_any_dtype(df[column])
                or any(
                    word in str(column).lower()
                    for word in ["date", "time"]
                )
            ):
                converted = pd.to_datetime(
                    df[column],
                    errors="coerce",
                    format="mixed"
                )

                if converted.notna().sum() > 0:
                    date_candidates.append(column)

        if date_candidates:

            selected_date = st.selectbox(
                "Select Date Column",
                date_candidates
            )

            date_values = pd.to_datetime(
                df[selected_date],
                errors="coerce",
                format="mixed"
            )

            monthly_counts = (
                date_values.dropna()
                .dt.to_period("M")
                .value_counts()
                .sort_index()
            )

            if not monthly_counts.empty:

                fig, ax = plt.subplots(figsize=(10, 4))

                ax.plot(
                    monthly_counts.index.astype(str),
                    monthly_counts.values,
                    marker="o"
                )

                ax.set_title("Monthly Record Trend")
                ax.set_xlabel("Month")
                ax.set_ylabel("Number of Records")

                plt.xticks(rotation=45)
                fig.tight_layout()

                st.pyplot(fig)
                plt.close(fig)

        else:
            st.info("No suitable date column detected.")

        st.success("Visualizations generated successfully!")


elif page == "Business Insights":

    st.header("💡 Business Insights")
    st.info("Business insights functionality will be added next.")

elif page == "Download Reports":

    st.header("📥 Download Reports")
    st.info("Report download functionality will be added next.")
