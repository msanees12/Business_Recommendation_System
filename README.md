# From Data to Decisions: The Power of Machine Learning in Business Recommendations

## Business Recommendation System

An interactive machine-learning-based business dashboard that transforms retail data into meaningful business insights and recommendations.

## Project Overview

This project demonstrates how machine learning and data analysis can support business decision-making.

Using retail transaction data, the system analyses customer behaviour, identifies customer segments, discovers product associations and generates actionable business insights.

## Key Features

1. Home Dashboard
2. Data Analysis
3. Visualizations
4. Customer Segmentation using K-Means
5. Product Recommendations using Apriori
6. Business Insights
7. Download Reports
8. Admin and User Authentication
9. User Registration
10. Admin Approval and Rejection of Registrations

## Technologies Used

- Python
- Streamlit
- Pandas
- NumPy
- Matplotlib
- Scikit-learn
- MLxtend
- Supabase
- Git and GitHub

## Machine Learning Algorithms

### K-Means Clustering
Used for customer segmentation based on purchasing behaviour.

### Apriori Algorithm
Used for association-rule mining and product recommendations.

## Database

Supabase stores user registration details and manages account approval status.

Passwords are stored as PBKDF2-SHA256 hashes with individual salts.

## Project Structure

- app.py
- requirements.txt
- .gitignore
- notebooks/

## Installation and Execution

Clone the repository:

    git clone https://github.com/msanees12/Business_Recommendation_System.git

Navigate to the project folder:

    cd Business_Recommendation_System

Install dependencies:

    pip install -r requirements.txt

Configure the required Streamlit and Supabase secrets locally.

Run the application:

    streamlit run app.py

## Live Application

https://business-recommendation-system.streamlit.app

## Project Objective

The objective is to demonstrate how machine learning can transform raw business data into useful information, helping businesses understand customers, discover product relationships and make better decisions.

## Author

Developed as a final-year academic project.

**Project Title:** From Data to Decisions: The Power of Machine Learning in Business Recommendations
