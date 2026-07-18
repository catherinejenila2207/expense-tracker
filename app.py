"""
Personal Expense Tracker
-------------------------
A Streamlit web app that lets a user log daily expenses, view spending
summaries (by category, overall, and over time), and persist data
between sessions using a local JSON file.
Run locally:
    pip install -r requirements.txt
    streamlit run app.py
"""

import json
import os
from datetime import datetime, date

import pandas as pd
import streamlit as st
import plotly.express as px

# --------------------------------------------------------------------------
# Configuration & constants
# --------------------------------------------------------------------------
DATA_FILE = "expenses.json"
CATEGORIES = [
    "Food", "Transport", "Entertainment", "Utilities",
    "Rent", "Shopping", "Health", "Education", "Other",
]

st.set_page_config(
    page_title="Personal Expense Tracker",
    page_icon="💰",
    layout="wide",
)

# --------------------------------------------------------------------------
# Data persistence (file handling) — mirrors load_expenses()/save_expenses()
# from the CLI version so the same logic doubles as a working example of
# "file handling" required by the assignment.
# --------------------------------------------------------------------------
def load_expenses() -> list[dict]:
    """Load expense records from the JSON file. Returns [] if none exist."""
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return []


def save_expenses(expenses: list[dict]) -> None:
    """Persist the current list of expense dicts to the JSON file."""
    with open(DATA_FILE, "w") as f:
        json.dump(expenses, f, indent=2, default=str)


def add_expense(amount: float, category: str, exp_date: str, note: str) -> None:
    expenses = st.session_state.expenses
    expenses.append({
        "id": (max([e["id"] for e in expenses], default=0) + 1),
        "amount": round(float(amount), 2),
        "category": category,
        "date": exp_date,
        "note": note,
    })
    save_expenses(expenses)


def delete_expense(expense_id: int) -> None:
    st.session_state.expenses = [
        e for e in st.session_state.expenses if e["id"] != expense_id
    ]
    save_expenses(st.session_state.expenses)


def update_expense(expense_id: int, amount: float, category: str, exp_date: str, note: str) -> None:
    for e in st.session_state.expenses:
        if e["id"] == expense_id:
            e.update({
                "amount": round(float(amount), 2),
                "category": category,
                "date": exp_date,
                "note": note,
            })
    save_expenses(st.session_state.expenses)


# --------------------------------------------------------------------------
# Session state init
# --------------------------------------------------------------------------
if "expenses" not in st.session_state:
    st.session_state.expenses = load_expenses()

if "edit_id" not in st.session_state:
    st.session_state.edit_id = None


def get_df() -> pd.DataFrame:
    df = pd.DataFrame(st.session_state.expenses)
    if df.empty:
        return pd.DataFrame(columns=["id", "amount", "category", "date", "note"])
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values("date", ascending=False)


# --------------------------------------------------------------------------
# Sidebar — Add / Edit expense form
# --------------------------------------------------------------------------
st.sidebar.title("💰 Add Expense")

editing = st.session_state.edit_id is not None
edit_record = None
if editing:
    edit_record = next(
        (e for e in st.session_state.expenses if e["id"] == st.session_state.edit_id),
        None,
    )
    if edit_record is None:
        st.session_state.edit_id = None
        editing = False

with st.sidebar.form("expense_form", clear_on_submit=not editing):
    amount = st.number_input(
        "Amount ($)", min_value=0.01, step=1.0,
        value=float(edit_record["amount"]) if editing else 1.0,
    )
    category = st.selectbox(
        "Category", CATEGORIES,
        index=CATEGORIES.index(edit_record["category"]) if editing and edit_record["category"] in CATEGORIES else 0,
    )
    exp_date = st.date_input(
        "Date",
        value=pd.to_datetime(edit_record["date"]).date() if editing else date.today(),
    )
    note = st.text_input("Note (optional)", value=edit_record["note"] if editing else "")

    col1, col2 = st.columns(2)
    submit_label = "Update Expense" if editing else "Add Expense"
    submitted = col1.form_submit_button(submit_label, use_container_width=True)
    cancel = col2.form_submit_button("Cancel", use_container_width=True) if editing else False

    if submitted:
        if editing:
            update_expense(st.session_state.edit_id, amount, category, str(exp_date), note)
            st.session_state.edit_id = None
            st.sidebar.success("Expense updated!")
        else:
            add_expense(amount, category, str(exp_date), note)
            st.sidebar.success("Expense added!")
        st.rerun()

    if cancel:
        st.session_state.edit_id = None
        st.rerun()

# --------------------------------------------------------------------------
# Main page
# --------------------------------------------------------------------------
st.title("💰 Personal Expense Tracker")
st.caption("Track daily expenses, view spending summaries, and manage records — all saved locally.")

df = get_df()

if df.empty:
    st.info("No expenses logged yet. Add your first expense from the sidebar!")
else:
    total_spent = df["amount"].sum()
    this_month = df[df["date"].dt.to_period("M") == pd.Timestamp.today().to_period("M")]["amount"].sum()
    top_category = df.groupby("category")["amount"].sum().idxmax()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Spending", f"${total_spent:,.2f}")
    c2.metric("This Month", f"${this_month:,.2f}")
    c3.metric("Top Category", top_category)
    c4.metric("Total Records", len(df))

    st.divider()

    tab1, tab2, tab3 = st.tabs(["📊 Summary", "📋 All Expenses", "📈 Trends"])

    # ---- Summary tab: total by category ----
    with tab1:
        left, right = st.columns([2, 1])
        cat_summary = (
            df.groupby("category")["amount"].sum().sort_values(ascending=False).reset_index()
        )
        with left:
            fig = px.bar(
                cat_summary, x="category", y="amount", color="category",
                title="Total Spending by Category", text_auto=".2f",
            )
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        with right:
            fig_pie = px.pie(cat_summary, names="category", values="amount", title="Share of Spend")
            st.plotly_chart(fig_pie, use_container_width=True)

        st.subheader("Filter by category")
        chosen_cat = st.selectbox("Category", ["All"] + CATEGORIES, key="filter_cat")
        filtered = df if chosen_cat == "All" else df[df["category"] == chosen_cat]
        st.metric(f"Total — {chosen_cat}", f"${filtered['amount'].sum():,.2f}")

    # ---- All expenses tab: table with edit/delete ----
    with tab2:
        st.subheader("All Records")
        for _, row in df.iterrows():
            cols = st.columns([1.2, 1.5, 1.5, 2.5, 0.8, 0.8])
            cols[0].write(row["date"].strftime("%Y-%m-%d"))
            cols[1].write(f"${row['amount']:,.2f}")
            cols[2].write(row["category"])
            cols[3].write(row["note"] or "—")
            if cols[4].button("✏️", key=f"edit_{row['id']}"):
                st.session_state.edit_id = int(row["id"])
                st.rerun()
            if cols[5].button("🗑️", key=f"del_{row['id']}"):
                delete_expense(int(row["id"]))
                st.rerun()

        csv = df.drop(columns=["id"]).to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Download as CSV", csv, "expenses.csv", "text/csv")

    # ---- Trends tab: daily / weekly / monthly ----
    with tab3:
        granularity = st.radio("Group by", ["Daily", "Weekly", "Monthly"], horizontal=True)
        freq_map = {"Daily": "D", "Weekly": "W", "Monthly": "M"}
        trend = (
            df.set_index("date")
            .resample(freq_map[granularity])["amount"]
            .sum()
            .reset_index()
        )
        fig_trend = px.line(
            trend, x="date", y="amount", markers=True,
            title=f"{granularity} Spending Over Time",
        )
        st.plotly_chart(fig_trend, use_container_width=True)

st.divider()
st.caption("Built with Streamlit · Data persisted in expenses.json · Source available on GitHub")