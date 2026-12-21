# ==========================================
# PRODUCT RECOMMENDATIONS
# ==========================================

elif page == "Product Recommendations":

    st.title("🛒 Product Recommendations")

    st.write(
        "Select a country and product to generate "
        "business recommendations."
    )

    valid_sales = sales_df.dropna(
        subset=[
            "Country",
            "Description",
            "InvoiceNo"
        ]
    ).copy()

    valid_sales = valid_sales[
        (valid_sales["Quantity"] > 0)
        & (valid_sales["UnitPrice"] > 0)
    ]

    # Country Selection

    countries = sorted(
        valid_sales["Country"].unique().tolist()
    )

    country = st.selectbox(
        "Select Country",
        ["All Countries"] + countries
    )

    if country == "All Countries":

        country_data = valid_sales.copy()

    else:

        country_data = valid_sales[
            valid_sales["Country"] == country
        ].copy()

    if country_data.empty:

        st.warning(
            "No sales data available for this country."
        )

        st.stop()

    # Product Selection

    products = sorted(
        country_data["Description"].unique().tolist()
    )

    selected_product = st.selectbox(
        "Select Product",
        products
    )

    st.subheader("Selected Product")

    st.write("Country:", country)

    st.write("Product:", selected_product)

    # Generate Recommendations

    if st.button("Generate Recommendations"):

        baskets = (
            country_data.groupby("InvoiceNo")[
                "Description"
            ]
            .apply(set)
        )

        total_baskets = len(baskets)

        selected_baskets = baskets[
            baskets.apply(
                lambda items: selected_product in items
            )
        ]

        selected_count = len(selected_baskets)

        results = []

        if selected_count > 0:

            for product in products:

                if product == selected_product:
                    continue

                product_count = baskets.apply(
                    lambda items: product in items
                ).sum()

                together_count = selected_baskets.apply(
                    lambda items: product in items
                ).sum()

                if together_count == 0:
                    continue

                support = (
                    together_count / total_baskets
                )

                confidence = (
                    together_count / selected_count
                )

                expected = (
                    product_count / total_baskets
                )

                lift = (
                    confidence / expected
                    if expected > 0
                    else 0
                )

                results.append({
                    "Product": selected_product,
                    "Recommended Product": product,
                    "Country": country,
                    "Support (%)": round(
                        support * 100, 2
                    ),
                    "Confidence (%)": round(
                        confidence * 100, 2
                    ),
                    "Lift": round(lift, 3),
                    "Co-purchase Count": int(
                        together_count
                    )
                })

        if results:

            recommendations = pd.DataFrame(results)

            recommendations = recommendations.sort_values(
                by=["Confidence (%)", "Lift"],
                ascending=False
            ).head(10)

            st.success(
                "Product recommendations generated!"
            )

            st.subheader("Top 10 Recommendations")

            st.dataframe(
                recommendations,
                use_container_width=True
            )

            a, b = st.columns(2)

            a.metric(
                "Matching Invoices",
                selected_count
            )

            b.metric(
                "Recommended Products",
                len(recommendations)
            )

            st.subheader("Recommendation Chart")

            st.bar_chart(
                recommendations.set_index(
                    "Recommended Product"
                )["Confidence (%)"]
            )

            st.download_button(
                "Download Recommendations",
                recommendations.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name="country_recommendations.csv",
                mime="text/csv"
            )

        else:

            st.info(
                "No co-purchase recommendations found "
                "for this product and country."
            )

    st.markdown("---")

    st.caption(
        "Recommendations are calculated using "
        "historical product co-purchases. "
        "Confidence and lift measure association, "
        "not prediction accuracy."
    )
