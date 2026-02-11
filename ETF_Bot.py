#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import streamlit as st
import os
import requests
import re
import openai

openai.api_key = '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'


# Function to fetch stock data
def fetch_stock_data(category):
    url = f"https://yahoo-finance15.p.rapidapi.com/api/yahoo/co/collections/{category}"
    headers = {
        "x-rapidapi-key": "eccecf376bmsh43a7d42a29d959ep1d3739jsn09bdac97bcc0",
        "x-rapidapi-host": "yahoo-finance15.p.rapidapi.com"
    }
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()
        return data.get("body", [])
    except requests.exceptions.RequestException as e:
        return {"error": str(e)}

# Function to extract the number (N) from the user query
def extract_top_n(query):
    match = re.search(r'top (\d+)', query.lower())
    if match:
        return int(match.group(1))
    return 1  # Default to 1 if no number is found

# Function to generate a dynamic function based on user query
def generate_dynamic_function(query, stock_data, top_n, sort_order):
    prompt = f"""
    Write a Python function named 'user_defined_function' that takes three arguments:
    1. stock_data: a list of stock dictionaries.
    2. top_n: an integer specifying the number of results to return.
    3. sort_order: a string which can either be 'asc' for ascending or 'desc' for descending.

    The function should return a list of dictionaries containing the following fields:
    - 'symbol'
    - 'regularMarketVolume'
    - 'regularMarketChangePercent'

    Sort the stocks by 'regularMarketVolume' based on the sort_order.
    For each stock, if any of the fields are missing, substitute None. Return the first `top_n` results or fewer if the data has fewer entries.

    Example function:
    ```
    def user_defined_function(stock_data, top_n, sort_order):
        sorted_data = sorted(stock_data, key=lambda x: x.get('regularMarketVolume', 0), reverse=(sort_order == 'desc'))
        result = [
            {{
                "symbol": stock.get("symbol"),
                "regularMarketVolume": stock.get("regularMarketVolume"),
                "regularMarketChangePercent": stock.get("regularMarketChangePercent")
            }}
            for stock in sorted_data[:top_n]
        ]
        return result
    ```
    """
    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=300,
        temperature=0.7
    )
    return response['choices'][0]['message']['content'].strip()

# Function to execute dynamically generated function
def execute_dynamic_function(dynamic_code, stock_data, top_n, sort_order):
    try:
        local_vars = {'top_n': top_n, 'stock_data': stock_data, 'sort_order': sort_order}
        exec(dynamic_code, globals(), local_vars)

        user_defined_function = local_vars.get("user_defined_function")
        if callable(user_defined_function):
            return user_defined_function(stock_data, top_n, sort_order)
        else:
            return {"error": "Dynamic function is not callable."}
    except Exception as e:
        return {"error": f"Error executing generated function: {str(e)}"}

# Streamlit interface
def main():
    st.title("ETF Market Overview Bot")
    st.write("Ask about stock data using natural language queries like:")
    st.code("What are the top 5 most active stocks?")

    user_query = st.text_input("Enter your query", "")

    if user_query:
        st.write("Processing your query...")
        category_map = {
            "most active": "most_actives",
            "highest price": "most_actives",
            "gainers": "day_gainers",
            "losers": "day_losers",
            "trending": "most_actives",
            "least active": "most_actives",  # New case for least active
        }

        category = next((cat for key, cat in category_map.items() if key in user_query.lower()), None)

        if not category:
            st.error("Category not recognized. Please refine your query.")
            return

        stock_data = fetch_stock_data(category)
        if "error" in stock_data:
            st.error(stock_data["error"])
            return

        top_n = extract_top_n(user_query)
        if not top_n:
            top_n = 5  # Default to 5 if no specific number is requested

        # Determine the sort order based on the query
        if "least active" in user_query.lower():
            sort_order = "asc"  # Ascending order for least active stocks
        else:
            sort_order = "desc"  # Descending order for most active stocks

        dynamic_code = generate_dynamic_function(user_query, stock_data, top_n, sort_order)
        result = execute_dynamic_function(dynamic_code, stock_data, top_n, sort_order)

        # If dynamic function fails, fallback to the hardcoded method
        if "error" in result:
            st.warning("Dynamic function failed. Displaying fallback data.")
            sorted_data = sorted(stock_data, key=lambda x: x.get("regularMarketVolume", 0), reverse=(sort_order == "desc"))
            filtered_data = [
                {"symbol": stock.get("symbol"),
                 "regularMarketVolume": stock.get("regularMarketVolume"),
                 "regularMarketChangePercent": stock.get("regularMarketChangePercent")}
                for stock in sorted_data[:top_n]
            ]
        else:
            filtered_data = result

        # Format filtered_data as plain text
        plain_text_output = "\n\n".join(
            f"Symbol: {entry.get('symbol')}\n"
            f"Regular Market Volume: {entry.get('regularMarketVolume')}\n"
            f"Regular Market Change Percent: {entry.get('regularMarketChangePercent')}"
            for entry in filtered_data
        )
        st.text(plain_text_output)

if __name__ == "__main__":
    main()