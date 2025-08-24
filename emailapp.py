# app.py

import streamlit as st
import pandas as pd
import re
import dns.resolver
import smtplib
import socket
from functools import lru_cache
import time

# ----------------------------
# Email Validation Functions
# ----------------------------
def is_valid_format(email):
    regex = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    return re.match(regex, email) is not None

@lru_cache(maxsize=5000)
def domain_exists(domain):
    try:
        socket.gethostbyname(domain)
        return True
    except socket.error:
        return False

@lru_cache(maxsize=5000)
def has_mx_record(domain):
    try:
        records = dns.resolver.resolve(domain, 'MX')
        return len(records) > 0
    except Exception:
        return False

def verify_smtp(email):
    domain = email.split('@')[-1]
    try:
        records = dns.resolver.resolve(domain, 'MX')
        mx_record = str(records[0].exchange)
        server = smtplib.SMTP(timeout=5)
        server.connect(mx_record)
        server.helo(socket.gethostname())
        server.mail('test@example.com')
        code, _ = server.rcpt(email)
        server.quit()
        return code == 250
    except Exception:
        return False

def validate_email(email, mode="mx"):
    if not is_valid_format(email):
        return '❌ Invalid Format'
    domain = email.split('@')[-1]
    if mode in ["mx", "smtp"]:
        if not domain_exists(domain):
            return '❌ Domain not found'
        if not has_mx_record(domain):
            return '❌ No MX record'
    if mode == "smtp":
        return '✅ Valid' if verify_smtp(email) else '❌ SMTP check failed'
    return '✅ Valid'

# ----------------------------
# Streamlit App UI
# ----------------------------
st.set_page_config(page_title="Email Validator", page_icon="📧", layout="wide")

st.title("Email Validation Tool For Atlantic Coast Automotives")
st.write("Validate single or bulk email addresses (supports 10K rows).")

# Sidebar
mode = st.sidebar.radio("Choose Validation Type:", ["Single Email", "Bulk CSV Upload"])

validation_mode = st.sidebar.radio(
    "Validation Depth:",
    ["Format Only", "Format + Domain/MX", "Full (with SMTP)"]
)
mode_map = {
    "Format Only": "format",
    "Format + Domain/MX": "mx",
    "Full (with SMTP)": "smtp"
}
selected_mode = mode_map[validation_mode]

# Single Email
if mode == "Single Email":
    email_input = st.text_input("Enter an email to validate:")
    if st.button("Check Email"):
        if email_input.strip():
            with st.spinner("Validating..."):
                result = validate_email(email_input.strip(), selected_mode)
            st.write(f"**Result:** {result}")
        else:
            st.warning("⚠️ Please enter an email address.")

# Bulk CSV
elif mode == "Bulk CSV Upload":
    uploaded_file = st.file_uploader("Upload CSV file with emails", type=["csv"])
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file)
        email_col = df.columns[0]
        st.write(f"📂 Detected email column: **{email_col}**")
        if st.button("✅ Validate Emails"):
            progress_bar = st.progress(0)
            status_text = st.empty()
            results = []
            total = len(df)
            for i, email in enumerate(df[email_col].astype(str), 1):
                results.append(validate_email(email, selected_mode))
                progress = int(i / total * 100)
                progress_bar.progress(progress)
                status_text.text(f"Processing {i}/{total} emails...")
                time.sleep(0.001)
            df['status'] = results
            valid_count = (df['status'].str.contains("✅")).sum()
            invalid_count = total - valid_count
            valid_pct = (valid_count / total * 100) if total > 0 else 0
            st.success("Validation complete!")
            st.metric("Total Emails", total)
            st.metric("Valid Emails", f"{valid_count} ({valid_pct:.2f}%)")
            st.metric("Invalid Emails", invalid_count)
            st.dataframe(df.head(50))
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Download Full Results", data=csv,
                               file_name="validated_emails.csv", mime="text/csv")
